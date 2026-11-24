package uk.ac.bham.grippercapture;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.hardware.*;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.media.ExifInterface;
import android.os.*;
import android.util.Size;
import android.view.*;
import android.widget.*;
import org.json.JSONObject;
import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.*;

/** Rear-camera JPEG capture; preview resolution is independent of the saved still. */
public final class StillCameraActivity extends Activity implements SensorEventListener {
    private TextureView texture;
    private JSONObject sceneGuide=new JSONObject();
    private GuideOverlayView guideOverlay;
    private CheckBox showGuide;
    private TextView guideCaption;
    private String guideLegend="";
    private boolean fieldMode=false;
    private long lastGuideUpdate=0;
    private FrameLayout previewArea;
    private Button shutter;
    private CheckBox torchSwitch;
    private volatile boolean torchEnabled=false,torchAtCapture=false;
    private boolean torchAvailable=false;
    private volatile boolean guideShownAtCapture=true;
    private TextView status;
    private HandlerThread thread;
    private Handler cameraHandler;
    private CameraDevice camera;
    private CameraCaptureSession session;
    private ImageReader reader;
    private CaptureRequest.Builder preview;
    private Size stillSize,previewSize;
    private String cameraId;
    private int sensorOrientation=90;
    private volatile boolean opening=false,closed=true,shooting=false,exposureRequested=false;
    private long captureTime;
    private double capturedTilt=Double.NaN;
    private volatile double tilt=Double.NaN;
    private SensorManager sensors;
    private String afState="unavailable";
    private Float focusDistance;
    private Long exposureNs;
    private Integer sensitivity;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        sensors=(SensorManager)getSystemService(SENSOR_SERVICE);
        try{sceneGuide=new JSONObject(getIntent().getStringExtra("scene_guide"));}catch(Exception ignored){}
        fieldMode=sceneGuide.optBoolean("field_test");
        LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(Color.rgb(19,23,30));
        status=new TextView(this);status.setTextColor(Color.WHITE);status.setPadding(24,20,24,20);status.setText("12 MP · portrait 3:4\nOpening the rear still camera…");root.addView(status);
        torchSwitch=new CheckBox(this);torchSwitch.setText("Torch · continuous light for preview + photo");torchSwitch.setTextColor(Color.WHITE);torchSwitch.setPadding(20,0,20,0);torchSwitch.setEnabled(false);root.addView(torchSwitch);
        torchSwitch.setOnCheckedChangeListener((button,checked)->{
            if(shooting)return;torchEnabled=checked&&torchAvailable;getSharedPreferences("camera_options",MODE_PRIVATE).edit().putBoolean("torch",torchEnabled).apply();
            if(cameraHandler!=null)cameraHandler.post(()->{try{if(session!=null&&preview!=null&&!closed){preview.set(CaptureRequest.FLASH_MODE,torchEnabled?CaptureRequest.FLASH_MODE_TORCH:CaptureRequest.FLASH_MODE_OFF);session.setRepeatingRequest(preview.build(),captureResults,cameraHandler);runOnUiThread(this::updateStatus);}}catch(Exception e){fail("Could not set torch: "+e.getMessage());}});
        });
        guideCaption=new TextView(this);guideCaption.setTextColor(Color.rgb(170,220,190));guideCaption.setTextSize(11);guideCaption.setPadding(20,6,20,6);root.addView(guideCaption);
        org.json.JSONArray guideItems=sceneGuide.optJSONArray("items");if(guideItems!=null)for(int i=0;i<guideItems.length();i++){JSONObject item=guideItems.optJSONObject(i);if(item!=null)guideLegend+=(i==0?"":" | ")+(i+1)+": "+(item.isNull("pad_id")?"hardware":item.optString("pad_id"))+" "+item.optString("material");}
        if(guideLegend.isEmpty())guideLegend=fieldMode?"Fixed-mount field test · "+sceneGuide.optString("task_id"):"No target pads in this suggested scene";
        guideCaption.setText(guideLegend+"\nTarget tilt: "+sceneGuide.optInt("camera_tilt_degrees",5)+"° from overhead · approximate guide");
        LinearLayout guideControls=new LinearLayout(this);showGuide=new CheckBox(this);showGuide.setText("Position guide");showGuide.setTextColor(Color.WHITE);showGuide.setChecked(true);guideControls.addView(showGuide,new LinearLayout.LayoutParams(0,-2,1));Button referenceButton=new Button(this);referenceButton.setText("Show example");guideControls.addView(referenceButton,new LinearLayout.LayoutParams(0,-2,1));root.addView(guideControls);
        ImageView reference=new ImageView(this);reference.setAdjustViewBounds(true);reference.setScaleType(ImageView.ScaleType.FIT_CENTER);reference.setVisibility(View.GONE);root.addView(reference,new LinearLayout.LayoutParams(-1,(int)(180*getResources().getDisplayMetrics().density)));
        try{String asset=sceneGuide.optString("asset");if(asset.matches("guides/atlas[0-9]{2}\\.jpg")){JSONObject r=sceneGuide.getJSONObject("rect");try(InputStream in=getAssets().open(asset)){BitmapRegionDecoder decoder=BitmapRegionDecoder.newInstance(in,false);Bitmap tile=decoder.decodeRegion(new Rect(r.getInt("x"),r.getInt("y"),r.getInt("x")+r.getInt("width"),r.getInt("y")+r.getInt("height")),null);reference.setImageBitmap(tile);decoder.recycle();}}}catch(Exception ignored){}
        referenceButton.setOnClickListener(v->{boolean visible=reference.getVisibility()==View.VISIBLE;reference.setVisibility(visible?View.GONE:View.VISIBLE);referenceButton.setText(visible?"Show example":"Hide example");});
        if(fieldMode){showGuide.setChecked(false);guideControls.setVisibility(View.GONE);guideCaption.setText(guideLegend+"\nKeep the phone mount and lighting consistent. Every saved trial is retained.");}
        previewArea=new FrameLayout(this);previewArea.setBackgroundColor(Color.BLACK);root.addView(previewArea,new LinearLayout.LayoutParams(-1,0,1));
        texture=new TextureView(this);previewArea.addView(texture,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));guideOverlay=new GuideOverlayView(this,sceneGuide);previewArea.addView(guideOverlay,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));if(fieldMode)guideOverlay.setVisibility(View.GONE);showGuide.setOnCheckedChangeListener((button,checked)->guideOverlay.setVisibility(checked?View.VISIBLE:View.GONE));
        LinearLayout buttons=new LinearLayout(this);buttons.setPadding(16,16,16,20);
        Button cancel=new Button(this);cancel.setText("Cancel");cancel.setOnClickListener(v->finish());buttons.addView(cancel,new LinearLayout.LayoutParams(0,-2,1));
        shutter=new Button(this);shutter.setText("Capture 12 MP");shutter.setEnabled(false);shutter.setOnClickListener(v->focusAndCapture());buttons.addView(shutter,new LinearLayout.LayoutParams(0,-2,2));root.addView(buttons);
        if(Build.VERSION.SDK_INT>=30)root.setOnApplyWindowInsetsListener((v,insets)->{Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());v.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;});
        setContentView(root);getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        previewArea.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->fitPreview());
        texture.setSurfaceTextureListener(new TextureView.SurfaceTextureListener(){
            @Override public void onSurfaceTextureAvailable(SurfaceTexture t,int w,int h){openCamera();}
            @Override public void onSurfaceTextureSizeChanged(SurfaceTexture t,int w,int h){}
            @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture t){return true;}
            @Override public void onSurfaceTextureUpdated(SurfaceTexture t){}
        });
    }
    private void fitPreview(){
        int w=previewArea.getWidth(),h=previewArea.getHeight();if(w==0||h==0)return;
        int unit=Math.min(w/3,h/4),fitW=unit*3,fitH=unit*4;
        FrameLayout.LayoutParams p=(FrameLayout.LayoutParams)texture.getLayoutParams();
        if(p.width!=fitW||p.height!=fitH){p.width=fitW;p.height=fitH;p.gravity=Gravity.CENTER;texture.setLayoutParams(p);FrameLayout.LayoutParams overlayParams=new FrameLayout.LayoutParams(fitW,fitH,Gravity.CENTER);guideOverlay.setLayoutParams(overlayParams);}
    }
    @Override protected void onResume(){super.onResume();closed=false;thread=new HandlerThread("StillCamera");thread.start();cameraHandler=new Handler(thread.getLooper());Sensor s=sensors.getDefaultSensor(Sensor.TYPE_GRAVITY);if(s!=null)sensors.registerListener(this,s,SensorManager.SENSOR_DELAY_UI);if(texture.isAvailable())openCamera();}
    @Override protected void onPause(){closed=true;shutter.setEnabled(false);sensors.unregisterListener(this);if(session!=null){session.close();session=null;}if(camera!=null){camera.close();camera=null;}if(reader!=null){reader.close();reader=null;}opening=false;if(thread!=null){thread.quitSafely();thread=null;}super.onPause();}
    private void fail(String message){runOnUiThread(()->{if(isFinishing())return;Intent result=new Intent();result.putExtra("error",message);setResult(RESULT_FIRST_USER,result);finish();});}
    private void openCamera(){
        if(closed||opening||camera!=null||cameraHandler==null)return;opening=true;
        cameraHandler.postDelayed(()->{
            if(closed)return;
            try{
                if(checkSelfPermission(Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED)throw new IOException("Allow camera permission before taking a photo.");
                CameraManager manager=(CameraManager)getSystemService(CAMERA_SERVICE);
                CameraCharacteristics chosen=null;
                for(String candidate:manager.getCameraIdList()){
                    CameraCharacteristics c=manager.getCameraCharacteristics(candidate);
                    if(!Integer.valueOf(CameraCharacteristics.LENS_FACING_BACK).equals(c.get(CameraCharacteristics.LENS_FACING)))continue;
                    StreamConfigurationMap map=c.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);if(map==null)continue;
                    Size selected=null;Size[] sizes=map.getOutputSizes(ImageFormat.JPEG);if(sizes==null)continue;
                    for(Size size:sizes)if(CaptureSizePolicy.acceptable(size.getWidth(),size.getHeight())&&(selected==null||(long)size.getWidth()*size.getHeight()<(long)selected.getWidth()*selected.getHeight()))selected=size;
                    if(selected!=null){cameraId=candidate;stillSize=selected;chosen=c;break;}
                }
                if(chosen==null)throw new IOException("No rear Camera2 JPEG mode near 12 MP in 4:3 is exposed. No lower-resolution image was saved.");
                torchAvailable=Boolean.TRUE.equals(chosen.get(CameraCharacteristics.FLASH_INFO_AVAILABLE));
                torchEnabled=torchAvailable&&getSharedPreferences("camera_options",MODE_PRIVATE).getBoolean("torch",false);
                runOnUiThread(()->{torchSwitch.setChecked(torchEnabled);torchSwitch.setText(torchAvailable?"Torch · continuous light for preview + photo":"Torch unavailable on this camera");});
                Integer orientation=chosen.get(CameraCharacteristics.SENSOR_ORIENTATION);sensorOrientation=orientation==null?90:orientation;
                StreamConfigurationMap map=chosen.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                previewSize=new Size(640,480);long best=0;
                for(Size s:map.getOutputSizes(SurfaceTexture.class)){long n=(long)s.getWidth()*s.getHeight();if((long)s.getWidth()*3==(long)s.getHeight()*4&&s.getWidth()<=1920&&n>best){previewSize=s;best=n;}}
                reader=ImageReader.newInstance(stillSize.getWidth(),stillSize.getHeight(),ImageFormat.JPEG,2);reader.setOnImageAvailableListener(this::imageAvailable,cameraHandler);
                manager.openCamera(cameraId,new CameraDevice.StateCallback(){
                    @Override public void onOpened(CameraDevice c){opening=false;if(closed){c.close();return;}camera=c;startPreview();}
                    @Override public void onDisconnected(CameraDevice c){c.close();camera=null;if(!closed)fail("Camera disconnected. Reopen capture.");}
                    @Override public void onError(CameraDevice c,int error){c.close();camera=null;opening=false;if(!closed)fail("Camera unavailable ("+error+"). Stop other camera apps, then retry.");}
                },cameraHandler);
            }catch(Exception e){opening=false;if(!closed)fail(e.getMessage()==null?"Could not open still camera":e.getMessage());}
        },350); // Let the WebView's optional live preview release its camera first.
    }
    private void startPreview(){
        try{
            SurfaceTexture buffer=texture.getSurfaceTexture();buffer.setDefaultBufferSize(previewSize.getWidth(),previewSize.getHeight());Surface surface=new Surface(buffer);
            preview=camera.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);preview.addTarget(surface);preview.set(CaptureRequest.CONTROL_AF_MODE,CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);preview.set(CaptureRequest.CONTROL_AE_MODE,CaptureRequest.CONTROL_AE_MODE_ON);preview.set(CaptureRequest.FLASH_MODE,torchEnabled?CaptureRequest.FLASH_MODE_TORCH:CaptureRequest.FLASH_MODE_OFF);
            camera.createCaptureSession(Arrays.asList(surface,reader.getSurface()),new CameraCaptureSession.StateCallback(){
                @Override public void onConfigured(CameraCaptureSession s){if(closed){s.close();return;}session=s;try{s.setRepeatingRequest(preview.build(),captureResults,cameraHandler);runOnUiThread(()->{shutter.setEnabled(true);torchSwitch.setEnabled(torchAvailable);updateStatus();});}catch(Exception e){fail("Preview failed: "+e.getMessage());}}
                @Override public void onConfigureFailed(CameraCaptureSession s){fail("The camera rejected the 12 MP still/preview combination. No photo was saved.");}
            },cameraHandler);
        }catch(Exception e){fail("Camera preview failed: "+e.getMessage());}
    }
    private final CameraCaptureSession.CaptureCallback captureResults=new CameraCaptureSession.CaptureCallback(){
        @Override public void onCaptureCompleted(CameraCaptureSession s,CaptureRequest q,TotalCaptureResult r){
            if(shooting&&!exposureRequested){Integer a=r.get(CaptureResult.CONTROL_AF_STATE);if(a==null||a==CaptureResult.CONTROL_AF_STATE_FOCUSED_LOCKED||a==CaptureResult.CONTROL_AF_STATE_NOT_FOCUSED_LOCKED){afState=a==null?"unavailable":a.toString();takeStill();}}
        }
    };
    private void updateStatus(){status.setText("12 MP · width 3000 × height 4000 · 3:4\nRear camera · torch "+(torchEnabled?"ON":"OFF")+" · hold steady");}
    private void focusAndCapture(){
        if(session==null||shooting)return;shooting=true;guideShownAtCapture=showGuide.isChecked();shutter.setEnabled(false);torchSwitch.setEnabled(false);showGuide.setEnabled(false);status.setText("Focusing… hold steady");
        cameraHandler.post(()->{try{preview.set(CaptureRequest.CONTROL_AF_TRIGGER,CaptureRequest.CONTROL_AF_TRIGGER_START);session.capture(preview.build(),captureResults,cameraHandler);preview.set(CaptureRequest.CONTROL_AF_TRIGGER,CaptureRequest.CONTROL_AF_TRIGGER_IDLE);cameraHandler.postDelayed(()->{if(shooting&&!exposureRequested&&!closed){afState="focus_timeout";takeStill();}},1600);}catch(Exception e){fail("Could not focus: "+e.getMessage());}});
    }
    private void takeStill(){
        if(exposureRequested||closed||camera==null||session==null)return;exposureRequested=true;torchAtCapture=torchEnabled;capturedTilt=tilt;captureTime=System.currentTimeMillis();
        try{
            CaptureRequest.Builder still=camera.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);still.addTarget(reader.getSurface());still.set(CaptureRequest.CONTROL_AF_MODE,CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);still.set(CaptureRequest.CONTROL_AE_MODE,CaptureRequest.CONTROL_AE_MODE_ON);still.set(CaptureRequest.FLASH_MODE,torchAtCapture?CaptureRequest.FLASH_MODE_TORCH:CaptureRequest.FLASH_MODE_OFF);still.set(CaptureRequest.JPEG_QUALITY,(byte)95);still.set(CaptureRequest.JPEG_ORIENTATION,sensorOrientation);
            session.capture(still.build(),new CameraCaptureSession.CaptureCallback(){
                @Override public void onCaptureStarted(CameraCaptureSession s,CaptureRequest q,long timestamp,long frame){captureTime=System.currentTimeMillis();capturedTilt=tilt;}
                @Override public void onCaptureCompleted(CameraCaptureSession s,CaptureRequest q,TotalCaptureResult r){focusDistance=r.get(CaptureResult.LENS_FOCUS_DISTANCE);exposureNs=r.get(CaptureResult.SENSOR_EXPOSURE_TIME);sensitivity=r.get(CaptureResult.SENSOR_SENSITIVITY);}
                @Override public void onCaptureFailed(CameraCaptureSession s,CaptureRequest q,CaptureFailure f){fail("Still capture failed. Try again.");}
            },cameraHandler);
            cameraHandler.postDelayed(()->{if(!closed&&!isFinishing())fail("Still capture timed out. Reopen the camera and try again.");},12000);
        }catch(Exception e){fail("Could not capture still: "+e.getMessage());}
    }
    private void imageAvailable(ImageReader source){
        byte[] raw;
        try(Image image=source.acquireNextImage()){if(image==null)return;ByteBuffer buffer=image.getPlanes()[0].getBuffer();raw=new byte[buffer.remaining()];buffer.get(raw);}catch(Exception e){if(!closed)fail("Could not read camera JPEG");return;}
        try{
            ExifInterface exif=new ExifInterface(new ByteArrayInputStream(raw));int orientation=exif.getAttributeInt(ExifInterface.TAG_ORIENTATION,ExifInterface.ORIENTATION_NORMAL);
            Bitmap bitmap=BitmapFactory.decodeByteArray(raw,0,raw.length);if(bitmap==null)throw new IOException("Invalid camera JPEG");
            int rotation=orientation==ExifInterface.ORIENTATION_ROTATE_90?90:orientation==ExifInterface.ORIENTATION_ROTATE_180?180:orientation==ExifInterface.ORIENTATION_ROTATE_270?270:0;
            if(rotation==0&&bitmap.getWidth()>bitmap.getHeight())rotation=sensorOrientation;
            if(rotation!=0){Matrix m=new Matrix();m.postRotate(rotation);Bitmap upright=Bitmap.createBitmap(bitmap,0,0,bitmap.getWidth(),bitmap.getHeight(),m,true);if(upright!=bitmap)bitmap.recycle();bitmap=upright;}
            int originalWidth=bitmap.getWidth(),originalHeight=bitmap.getHeight();
            if(originalWidth<3000||originalHeight<4000||(long)originalWidth*4!=(long)originalHeight*3){bitmap.recycle();throw new IOException("Camera did not produce an upright 12 MP 3:4 image. No smaller/cropped photo was accepted.");}
            boolean resized=!CaptureSizePolicy.exactOutput(originalWidth,originalHeight);
            if(resized){Bitmap exact=Bitmap.createScaledBitmap(bitmap,3000,4000,true);if(exact!=bitmap)bitmap.recycle();bitmap=exact;}
            File photo=new File(getCacheDir(),"capture12mp.jpg"),metadata=new File(getCacheDir(),"capture12mp.json");
            boolean reencoded=rotation!=0||resized;
            try(FileOutputStream out=new FileOutputStream(photo)){if(reencoded){if(!bitmap.compress(Bitmap.CompressFormat.JPEG,95,out))throw new IOException("JPEG encoding failed");}else out.write(raw);out.getFD().sync();}finally{bitmap.recycle();}
            JSONObject result=new JSONObject();result.put("width",3000);result.put("height",4000);result.put("captured_at",Instant.ofEpochMilli(captureTime).toString());result.put("phone_tilt",Double.isNaN(capturedTilt)?JSONObject.NULL:capturedTilt);
            JSONObject settings=new JSONObject();settings.put("capture_api","Camera2 TEMPLATE_STILL_CAPTURE");settings.put("camera_id",cameraId);settings.put("native_jpeg_width",stillSize.getWidth());settings.put("native_jpeg_height",stillSize.getHeight());settings.put("upright_native_width",originalWidth);settings.put("upright_native_height",originalHeight);settings.put("output_width",3000);settings.put("output_height",4000);settings.put("megapixels",12);settings.put("aspect_ratio","3:4 portrait");settings.put("downsampled_to_exact_12mp",resized);settings.put("upscaled",false);settings.put("jpeg_reencoded",reencoded);settings.put("jpeg_quality",95);settings.put("torch_enabled",torchAtCapture);settings.put("torch_available",torchAvailable);settings.put("scene_guide_task_id",sceneGuide.optString("task_id"));settings.put("position_guide_shown",guideShownAtCapture);settings.put("lighting_mode",torchAtCapture?"continuous_phone_torch":"phone_torch_off");settings.put("sensor_orientation",sensorOrientation);settings.put("applied_rotation",rotation);settings.put("af_state",afState);settings.put("focus_distance_dioptres",focusDistance==null?JSONObject.NULL:focusDistance);settings.put("exposure_ns",exposureNs==null?JSONObject.NULL:exposureNs);settings.put("iso",sensitivity==null?JSONObject.NULL:sensitivity);result.put("settings",settings);
            try(FileOutputStream out=new FileOutputStream(metadata)){out.write(result.toString().getBytes(StandardCharsets.UTF_8));out.getFD().sync();}
            runOnUiThread(()->{if(!isFinishing()){setResult(RESULT_OK);finish();}});
        }catch(Exception e){fail("Photo was not accepted: "+e.getMessage());}
    }
    @Override public void onSensorChanged(SensorEvent e){double x=e.values[0],y=e.values[1],z=e.values[2],g=Math.sqrt(x*x+y*y+z*z);if(g>0)tilt=Math.toDegrees(Math.acos(Math.min(1,Math.abs(z)/g)));if(guideCaption!=null&&!shooting&&SystemClock.elapsedRealtime()-lastGuideUpdate>700){lastGuideUpdate=SystemClock.elapsedRealtime();guideCaption.setText(guideLegend+"\nTarget "+sceneGuide.optInt("camera_tilt_degrees",5)+"° · current ≈ "+Math.round(tilt)+"° from overhead (horizontal table)");}}
    @Override public void onAccuracyChanged(Sensor s,int accuracy){}
}
