package uk.ac.bham.grippercapture;
import android.content.Context;
import android.graphics.*;
import android.view.View;
import org.json.*;

/** Positioning hints only. This View is never part of the camera JPEG surface. */
public final class GuideOverlayView extends View {
    private final JSONObject guide;
    public GuideOverlayView(Context context,JSONObject guide){super(context);this.guide=guide;setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);}
    @Override protected void onDraw(Canvas canvas){
        super.onDraw(canvas);Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);p.setColor(Color.rgb(150,245,205));p.setStrokeWidth(Math.max(2,getWidth()/160f));p.setPathEffect(new DashPathEffect(new float[]{10,7},0));
        JSONArray items=guide.optJSONArray("items");if(items==null)return;
        for(int i=0;i<items.length();i++)try{
            JSONObject item=items.getJSONObject(i);JSONArray outline=item.getJSONArray("outline_uv");Path path=new Path();
            for(int j=0;j<outline.length();j++){JSONArray point=outline.getJSONArray(j);float x=(float)point.getDouble(0)*getWidth(),y=(float)point.getDouble(1)*getHeight();if(j==0)path.moveTo(x,y);else path.lineTo(x,y);}path.close();p.setStyle(Paint.Style.STROKE);canvas.drawPath(path,p);
            JSONArray centre=item.getJSONArray("centre_uv");p.setStyle(Paint.Style.FILL);p.setTextSize(Math.max(13,getWidth()/22f));String id=item.isNull("pad_id")?"hardware":item.optString("pad_id");canvas.drawText((i+1)+" · "+id,(float)centre.getDouble(0)*getWidth()-20,(float)centre.getDouble(1)*getHeight(),p);
        }catch(JSONException ignored){}
    }
}
