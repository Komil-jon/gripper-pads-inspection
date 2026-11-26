package uk.ac.bham.grippercapture;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.widget.EditText;
import android.os.Build;
import android.graphics.Insets;
import android.view.WindowInsets;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.hardware.Sensor;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.webkit.*;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.zip.*;

/** Local bundled UI, Android camera permission/storage, and private-LAN inference. */
public final class MainActivity extends Activity implements SensorEventListener {
    private static final String ORIGIN = "https://appassets.androidplatform.net";
    private WebView web;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private SharedPreferences settings;
    private File captures;
    private FieldTestStore fieldTests;
    private String exportSessionId=null;
    private boolean exportPickerActive=false;
    private SensorManager sensors;
    private volatile double tilt = Double.NaN;
    private String stillRequestId=null;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        settings = getSharedPreferences("pairing", MODE_PRIVATE);
        captures = new File(getFilesDir(), "captures"); captures.mkdirs();
        fieldTests = new FieldTestStore(getFilesDir(),captures);
        sensors = (SensorManager)getSystemService(SENSOR_SERVICE);
        getWindow().setStatusBarColor(Color.rgb(19,23,30));
        getWindow().setNavigationBarColor(Color.rgb(19,23,30));
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(19,23,30));
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Bridge(), "AndroidCapture");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !r.getUrl().toString().startsWith(ORIGIN + "/assets/");
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                Uri uri=r.getUrl();
                if (!"https".equals(uri.getScheme()) || !"appassets.androidplatform.net".equals(uri.getHost()))
                    return response("text/plain", "External navigation blocked");
                if("/capture/current.jpg".equals(uri.getPath())) {
                    try {return new WebResourceResponse("image/jpeg",null,200,"OK",Collections.singletonMap("Cache-Control","no-store"),new FileInputStream(new File(getCacheDir(),"capture12mp.jpg")));}
                    catch(IOException e){return response("text/plain","No captured still");}
                }
                if(uri.getPath().matches("/captures/cap_[a-f0-9-]{36}/(image|overlay)\\.jpg")){
                    String[] bits=uri.getPath().split("/");
                    try{return new WebResourceResponse("image/jpeg",null,200,"OK",Collections.singletonMap("Cache-Control","no-store"),new FileInputStream(new File(new File(captures,bits[2]),bits[3])));}
                    catch(IOException e){return response("text/plain","Saved image unavailable");}
                }
                String name=uri.getPath().replaceFirst("^/assets/", "");
                if (name.contains("..") || !name.matches("[a-zA-Z0-9_./-]+")) return response("text/plain", "Not found");
                try {
                    String mime=name.endsWith(".js")?"application/javascript":name.endsWith(".css")?"text/css":name.endsWith(".json")?"application/json":name.endsWith(".png")?"image/png":name.endsWith(".jpg")?"image/jpeg":"text/html";
                    return new WebResourceResponse(mime,"UTF-8",getAssets().open(name));
                } catch(IOException e) { return response("text/plain", "Not found"); }
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onJsPrompt(WebView view,String url,String message,String defaultValue,JsPromptResult result) {
                EditText input=new EditText(MainActivity.this); input.setText(defaultValue);
                new AlertDialog.Builder(MainActivity.this).setTitle(message).setView(input)
                    .setPositiveButton("Save",(d,w)->result.confirm(input.getText().toString()))
                    .setNegativeButton("Cancel",(d,w)->result.cancel()).setOnCancelListener(d->result.cancel()).show();
                return true;
            }
            @Override public void onPermissionRequest(PermissionRequest request) {
                runOnUiThread(() -> {
                    if (request.getOrigin().toString().equals(ORIGIN + "/") || request.getOrigin().toString().equals(ORIGIN)) {
                        if(checkSelfPermission(Manifest.permission.CAMERA)==PackageManager.PERMISSION_GRANTED) {
                            for(String resource:request.getResources()) if(resource.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE)) {
                                request.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE}); return;
                            }
                        }
                    }
                    request.deny();
                });
            }
        });
        if(Build.VERSION.SDK_INT>=30) web.setOnApplyWindowInsetsListener((v,insets)->{
            Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
            v.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;
        });
        setContentView(web);
        if(checkSelfPermission(Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.CAMERA},10);
        web.loadUrl(ORIGIN + "/assets/index.html");
    }
    private WebResourceResponse response(String mime,String value) { return new WebResourceResponse(mime,"UTF-8",new ByteArrayInputStream(value.getBytes(StandardCharsets.UTF_8))); }
    private void callback(String function,JSONObject value) {
        runOnUiThread(() -> { if(web!=null) web.evaluateJavascript("window."+function+"("+value.toString()+")",null); });
    }
    private static JSONObject error(String message) { JSONObject o=new JSONObject();try{o.put("error",message);}catch(JSONException ignored){}return o; }
    private static String sha(byte[] bytes) throws Exception {
        StringBuilder b=new StringBuilder();for(byte v:MessageDigest.getInstance("SHA-256").digest(bytes))b.append(String.format(Locale.ROOT,"%02x",v&255));return b.toString();
    }
    private static String read(InputStream stream,int limit) throws IOException {
        ByteArrayOutputStream b=new ByteArrayOutputStream(); byte[] buffer=new byte[8192];int n;
        while((n=stream.read(buffer))!=-1){if(b.size()+n>limit)throw new IOException("Response too large");b.write(buffer,0,n);}return b.toString("UTF-8");
    }
    private static void atomicWrite(File target,byte[] bytes) throws IOException {
        File temp=new File(target.getParentFile(),target.getName()+".tmp");
        try(FileOutputStream out=new FileOutputStream(temp)){out.write(bytes);out.getFD().sync();}
        if(!temp.renameTo(target))throw new IOException("Could not commit file");
    }
    private JSONObject request(String body) throws Exception { return request("/predict",body); }
    private JSONObject request(String endpoint,String body) throws Exception {
        String base=settings.getString("server","").trim();
        if(base.isEmpty())throw new IOException("Pair the Mac server, or save without predictions.");
        base=ServerAddress.normalize(base);
        URL url=new URL(base+endpoint);
        if(!(url.getProtocol().equals("http")||url.getProtocol().equals("https")) || url.getUserInfo()!=null)throw new IOException("Invalid server URL");
        HttpURLConnection c=(HttpURLConnection)url.openConnection();
        c.setInstanceFollowRedirects(false);c.setConnectTimeout(5000);c.setReadTimeout(endpoint.equals("/inspect")?120000:30000);
        c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");
        c.setRequestProperty("Authorization","Bearer "+settings.getString("token",""));
        try {
            try(OutputStream out=c.getOutputStream()){out.write(body.getBytes(StandardCharsets.UTF_8));}
            int status=c.getResponseCode();
            if(status!=200){
                String message="Inference server returned "+status+". Check server, model and pairing token.";
                try(InputStream in=c.getErrorStream()){if(in!=null)message=new JSONObject(read(in,16384)).optString("error",message);}catch(Exception ignored){}
                throw new IOException(message);
            }
            try(InputStream in=c.getInputStream()){return new JSONObject(read(in,16*1024*1024));}
        } catch(Exception e){throw new IOException(ServerAddress.explain(base,e),e);} finally {c.disconnect();}
    }
    public final class Bridge {
        @JavascriptInterface public void stationRequest(String endpoint,String body){
            if(!endpoint.equals("next")&&!endpoint.equals("frame"))return;
            if(body.length()>6*1024*1024){callback("nativeStation",error("Frame too large"));return;}
            worker.execute(()->{
                try{callback("nativeStation",request("/station/"+endpoint,body));}
                catch(Exception e){callback("nativeStation",error(e.getMessage()));}
            });
        }
        // Android's own torch switch (what the quick-settings tile uses), for phones whose
        // WebView camera track offers no torch control. Returns "" or an error message.
        @JavascriptInterface public String setTorch(boolean on){
            try{
                CameraManager manager=(CameraManager)getSystemService(CAMERA_SERVICE);
                for(String id:manager.getCameraIdList()){
                    CameraCharacteristics c=manager.getCameraCharacteristics(id);
                    Boolean flash=c.get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
                    Integer facing=c.get(CameraCharacteristics.LENS_FACING);
                    if(Boolean.TRUE.equals(flash)&&facing!=null&&facing==CameraCharacteristics.LENS_FACING_BACK){manager.setTorchMode(id,on);return "";}
                }
                return "No rear flash found";
            }catch(Exception e){return String.valueOf(e.getMessage());}
        }
        @JavascriptInterface public String appVersion(){try{return getPackageManager().getPackageInfo(getPackageName(),0).versionName;}catch(Exception e){return "";}}
        @JavascriptInterface public String getConfig(){return new JSONObject(settings.getAll()).toString();}
        @JavascriptInterface public void setConfig(String server,String token){
            try {settings.edit().putString("server",ServerAddress.normalize(server)).putString("token",token.trim()).apply();}
            catch(Exception e){callback("nativeNotice",error(e.getMessage()));}
        }
        @JavascriptInterface public String localHttpAlternative(String server){return ServerAddress.localHttpAlternative(server);}
        @JavascriptInterface public void testConnection(String server,String token){worker.execute(()->{
            String base=server.trim();HttpURLConnection c=null;
            try {
                base=ServerAddress.normalize(server);
                if(token.trim().isEmpty())throw new IOException("Enter the pairing token from the Mac terminal.");
                c=(HttpURLConnection)new URL(base+"/health").openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(5000);c.setReadTimeout(10000);
                c.setRequestProperty("Authorization","Bearer "+token.trim());
                int code=c.getResponseCode();
                if(code==401)throw new IOException("The Mac responded, but the pairing token is incorrect. Copy the token from its terminal.");
                if(code!=200)throw new IOException("Server health check returned "+code+". Use the base URL printed by Start_field_test_server.command.");
                JSONObject health;try(InputStream in=c.getInputStream()){health=new JSONObject(read(in,1024*1024));}
                if(!health.optBoolean("ready")||!health.has("field_inspection_ready"))throw new IOException("This address is not a ready Gripper capture server.");
                settings.edit().putString("server",base).putString("token",token.trim()).apply();
                health.put("server",base);callback("nativeConnection",health);
            }catch(Exception e){callback("nativeConnection",error(ServerAddress.explain(base,e)));}
            finally{if(c!=null)c.disconnect();}
        });}
        @JavascriptInterface public String getState(){try{return new String(Files.readAllBytes(new File(getFilesDir(),"state.json").toPath()),StandardCharsets.UTF_8);}catch(Exception e){return "{}";}}
        @JavascriptInterface public void saveState(String state){try{new JSONObject(state);atomicWrite(new File(getFilesDir(),"state.json"),state.getBytes(StandardCharsets.UTF_8));}catch(Exception e){callback("nativeNotice",error("Could not save progress"));}}
        @JavascriptInterface public double getTilt(){return tilt;}
        @JavascriptInterface public String fieldSessions(){return fieldTests.sessions().toString();}
        @JavascriptInterface public void createFieldSession(String config){worker.execute(()->{
            try{callback("nativeFieldSession",fieldTests.create(new JSONObject(config)));}catch(Exception e){callback("nativeFieldSession",error(e.getMessage()));}
        });}
        @JavascriptInterface public void inspectFieldCapture(String captureId){worker.execute(()->{
            try{callback("nativeFieldInspection",fieldTests.inspect(captureId,q->request("/inspect",q.toString())));}
            catch(Exception e){JSONObject r=error(e.getMessage());try{r.put("capture_id",captureId);}catch(Exception ignored){}callback("nativeFieldInspection",r);}
        });}
        @JavascriptInterface public void reviewFieldCapture(String captureId,String input){worker.execute(()->{
            try{callback("nativeFieldReviewed",fieldTests.review(captureId,new JSONObject(input)));}catch(Exception e){callback("nativeFieldReviewed",error(e.getMessage()));}
        });}
        @JavascriptInterface public void exportFieldSession(String sessionId){runOnUiThread(()->openExport(sessionId));}
        @JavascriptInterface public void captureStill(String id,String guide){runOnUiThread(()->{
            if(stillRequestId!=null)return;
            stillRequestId=id;
            if(checkSelfPermission(Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.CAMERA},10);finishStill(error("Allow camera permission, then retry capture."));return;}
            web.evaluateJavascript("window.pauseCamera && window.pauseCamera()",ignored->{startActivityForResult(new Intent(MainActivity.this,StillCameraActivity.class).putExtra("scene_guide",guide),21);});
        });}
        @JavascriptInterface public void predict(String id,String image){
            if(image.length()>16*1024*1024){JSONObject e=error("Image too large");try{e.put("request_id",id);}catch(JSONException ignored){}callback("nativePrediction",e);return;}
            worker.execute(() -> {
                JSONObject result;
                try{JSONObject q=new JSONObject();q.put("request_id",id);q.put("image_base64",image);result=request(q.toString());}
                catch(Exception e){result=error(e.getMessage()==null?"Prediction failed":e.getMessage());}
                try{result.put("request_id",id);}catch(JSONException ignored){}
                callback("nativePrediction",result);
            });
        }
        @JavascriptInterface public void saveCapture(String image,String metadata){
            worker.execute(() -> {
                File staging=null;
                try{
                    if(image.length()>16*1024*1024)throw new IOException("Image too large");
                    byte[] bytes=Base64.decode(image.substring(image.indexOf(',')+1),Base64.DEFAULT);
                    if(bytes.length<4||(bytes[0]&255)!=255||(bytes[1]&255)!=216)throw new IOException("Expected a JPEG frame");
                    JSONObject m=new JSONObject(metadata);
                    if("field_evaluation".equals(m.optString("collection_role")))fieldTests.prepareCapture(m);
                    String hash=sha(bytes);
                    if(m.optJSONObject("camera_settings")!=null&&"Camera2 TEMPLATE_STILL_CAPTURE".equals(m.optJSONObject("camera_settings").optString("capture_api"))){
                        android.graphics.BitmapFactory.Options bounds=new android.graphics.BitmapFactory.Options();bounds.inJustDecodeBounds=true;android.graphics.BitmapFactory.decodeByteArray(bytes,0,bytes.length,bounds);
                        if(!CaptureSizePolicy.exactOutput(bounds.outWidth,bounds.outHeight)||!hash.equals(sha(Files.readAllBytes(new File(getCacheDir(),"capture12mp.jpg").toPath()))))throw new IOException("Native still must remain 3000 × 4000 and match the captured original");
                    }
                    JSONObject prediction=m.optJSONObject("prediction");
                    if(prediction!=null&&!prediction.has("error")&&!hash.equals(prediction.optString("image_sha256")))throw new IOException("Prediction does not belong to this captured image; retry capture");
                    String id="cap_"+UUID.randomUUID().toString();
                    m.put("capture_id",id);m.put("image_path","images/"+id+".jpg");m.put("image_sha256",hash);m.put("annotation_status","unlabelled");
                    staging=new File(captures,".pending_"+id);if(!staging.mkdir())throw new IOException("Could not create capture");
                    atomicWrite(new File(staging,"image.jpg"),bytes);
                    atomicWrite(new File(staging,"metadata.json"),m.toString(2).getBytes(StandardCharsets.UTF_8));
                    if(!staging.renameTo(new File(captures,id)))throw new IOException("Could not commit capture");
                    callback("nativeSaved",m);
                }catch(Exception e){
                    if(staging!=null&&staging.exists()){File[] files=staging.listFiles();if(files!=null)for(File f:files)f.delete();staging.delete();}
                    callback("nativeSaved",error(e.getMessage()==null?"Saving failed":e.getMessage()));
                }
            });
        }
        @JavascriptInterface public String savedCaptures(){
            JSONArray rows=new JSONArray();File[] dirs=captures.listFiles();
            if(dirs!=null)for(File d:dirs)if(d.getName().startsWith("cap_"))try{rows.put(new JSONObject(new String(Files.readAllBytes(new File(d,"metadata.json").toPath()),StandardCharsets.UTF_8)));}catch(Exception ignored){}
            return rows.toString();
        }
        @JavascriptInterface public void exportDataset(){runOnUiThread(() -> openExport(null));}
    }
    private void openExport(String sessionId){
        if(exportPickerActive)return;
        if(sessionId!=null&&!sessionId.matches("field_[a-f0-9-]{36}")){callback("nativeExported",error("Invalid field session"));return;}
        exportPickerActive=true;exportSessionId=sessionId;
        Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType("application/zip");
        intent.putExtra(Intent.EXTRA_TITLE,(sessionId==null?"Gripper_capture_":"Gripper_field_test_")+System.currentTimeMillis()+".zip");startActivityForResult(intent,20);
    }
    private void add(ZipOutputStream z,String name,byte[] bytes)throws IOException{z.putNextEntry(new ZipEntry(name));z.write(bytes);z.closeEntry();}
    private static String csv(String s){return "\""+s.replace("\"","\"\"")+"\"";}
    private void finishStill(JSONObject result){try{result.put("request_id",stillRequestId);}catch(JSONException ignored){}stillRequestId=null;callback("nativeStill",result);}
    @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){
        super.onActivityResult(requestCode,resultCode,data);
        if(requestCode==21){
            if(resultCode!=RESULT_OK){JSONObject e=error(data!=null?data.getStringExtra("error"):"Capture cancelled");try{e.put("cancelled",resultCode==RESULT_CANCELED);}catch(JSONException ignored){}finishStill(e);return;}
            worker.execute(()->{try{
                JSONObject result=new JSONObject(new String(Files.readAllBytes(new File(getCacheDir(),"capture12mp.json").toPath()),StandardCharsets.UTF_8));
                result.put("photo_url",ORIGIN+"/capture/current.jpg?v="+System.currentTimeMillis());finishStill(result);
            }catch(Exception e){finishStill(error("Could not read captured 12 MP photo"));}});return;
        }
        if(requestCode!=20)return;
        exportPickerActive=false;final String selectedSession=exportSessionId;exportSessionId=null;
        if(resultCode!=RESULT_OK||data==null||data.getData()==null)return;
        Uri dest=data.getData();
        worker.execute(() -> {
            int count=0;
            try {
            try(OutputStream stream=getContentResolver().openOutputStream(dest);ZipOutputStream z=new ZipOutputStream(stream)){
                List<JSONObject> exported=new ArrayList<>();
                StringBuilder index=new StringBuilder("capture_id,image_path,image_sha256,task_id,session_id,background,outcome,low_confidence,actual_items,collection_role,evaluation_session_id,trial_index,inspection_status,metadata_path\n");
                File[] dirs=captures.listFiles();if(dirs!=null){Arrays.sort(dirs,Comparator.comparing(File::getName));for(File d:dirs)if(d.getName().startsWith("cap_")){
                    JSONObject m=new JSONObject(new String(Files.readAllBytes(new File(d,"metadata.json").toPath()),StandardCharsets.UTF_8));String id=m.getString("capture_id");
                    if(selectedSession!=null&&(!"field_evaluation".equals(m.optString("collection_role"))||!selectedSession.equals(m.optString("evaluation_session_id"))))continue;
                    add(z,"images/"+id+".jpg",Files.readAllBytes(new File(d,"image.jpg").toPath()));
                    add(z,"metadata/"+id+".json",m.toString(2).getBytes(StandardCharsets.UTF_8));
                    for(String key:new String[]{"capture_id","image_path","image_sha256","task_id","session_id","background","outcome","low_confidence","actual_items","collection_role","evaluation_session_id","trial_index","inspection_status"})index.append(csv(m.optString(key))).append(',');
                    index.append(csv("metadata/"+id+".json")).append('\n');count++;exported.add(m);
                }}
                fieldTests.exportSidecars(z,selectedSession,exported);
                add(z,"manifest.csv",index.toString().getBytes(StandardCharsets.UTF_8));
                try(InputStream in=getAssets().open("capture_plan.json")){add(z,"capture_plan.json",read(in,4*1024*1024).getBytes(StandardCharsets.UTF_8));}
                try(InputStream in=getAssets().open("scene_guides.json")){add(z,"scene_guides.json",read(in,4*1024*1024).getBytes(StandardCharsets.UTF_8));}
                File state=new File(getFilesDir(),"state.json");if(state.isFile())add(z,"collection_state.json",Files.readAllBytes(state.toPath()));
                add(z,"README.txt",("Original JPEGs are in images/, metadata in metadata/. Field-test captures have collection_role=field_evaluation and are separate from the 200-task development collection. Their three-stage records, exact masks, anomaly scores and review overlays are in inspections/ and overlays/. evaluation_sessions.json freezes setup and first-success model/threshold identity; evaluation_manifest.csv preserves every attempted trial, including exclusions and missing results. evaluation_summary.json gives counts, not quantitative accuracy. Visual stage reviews are subjective, not ground-truth boxes/masks. Keep field-test images out of training and threshold tuning until final evaluation; later reuse makes them development data. Repeated views of one specimen are not independent specimens. Check original image and sidecar hashes with scripts/verify_capture_export.py. App export contains no pairing token.\n").getBytes(StandardCharsets.UTF_8));
            }
                JSONObject result=new JSONObject();result.put("exported",count);callback("nativeExported",result);
            }catch(Exception e){callback("nativeExported",error("Export failed: "+e.getMessage()));}
        });
    }
    @Override protected void onResume(){super.onResume();Sensor s=sensors.getDefaultSensor(Sensor.TYPE_GRAVITY);if(s!=null)sensors.registerListener(this,s,SensorManager.SENSOR_DELAY_UI);}
    @Override protected void onPause(){if(web!=null)web.evaluateJavascript("window.pauseCamera && window.pauseCamera()",null);sensors.unregisterListener(this);super.onPause();}
    @Override protected void onDestroy(){worker.shutdown();if(web!=null){web.removeJavascriptInterface("AndroidCapture");web.destroy();web=null;}super.onDestroy();}
    @Override public void onSensorChanged(SensorEvent e){double x=e.values[0],y=e.values[1],z=e.values[2],g=Math.sqrt(x*x+y*y+z*z);if(g>0)tilt=Math.toDegrees(Math.acos(Math.min(1,Math.abs(z)/g)));}
    @Override public void onAccuracyChanged(Sensor s,int accuracy){}
}
