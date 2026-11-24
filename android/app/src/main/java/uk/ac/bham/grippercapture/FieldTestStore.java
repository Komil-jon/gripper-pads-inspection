package uk.ac.bham.grippercapture;

import android.util.Base64;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.time.Instant;
import java.util.*;
import java.util.zip.*;

/** Phone-owned field records. Called on the activity's single storage worker. */
final class FieldTestStore {
    interface Transport { JSONObject inspect(JSONObject request) throws Exception; }
    private final File sessions, captures;
    FieldTestStore(File files, File captures) { this.captures=captures; sessions=new File(files,"field_sessions");sessions.mkdirs(); }
    static JSONObject read(File file) throws Exception { return new JSONObject(new String(Files.readAllBytes(file.toPath()),StandardCharsets.UTF_8)); }
    static void write(File file, byte[] bytes) throws Exception {
        File temp=new File(file.getParentFile(),file.getName()+".tmp");
        try(FileOutputStream out=new FileOutputStream(temp)){out.write(bytes);out.getFD().sync();}
        if(!temp.renameTo(file))throw new IOException("Could not save field record");
    }
    static void write(File file, JSONObject value) throws Exception { write(file,value.toString(2).getBytes(StandardCharsets.UTF_8)); }
    static String sha(byte[] bytes) throws Exception {
        StringBuilder s=new StringBuilder();for(byte b:MessageDigest.getInstance("SHA-256").digest(bytes))s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();
    }
    private File sessionFile(String id) throws IOException {
        if(!id.matches("field_[a-f0-9-]{36}"))throw new IOException("Invalid field session");
        return new File(sessions,id+".json");
    }
    private File captureDir(String id) throws IOException {
        if(!id.matches("cap_[a-f0-9-]{36}"))throw new IOException("Invalid capture identifier");
        return new File(captures,id);
    }
    JSONArray sessions() {
        JSONArray result=new JSONArray();File[] files=sessions.listFiles();
        if(files!=null){Arrays.sort(files,Comparator.comparing(File::getName));for(File f:files)if(f.getName().endsWith(".json"))try{result.put(read(f));}catch(Exception ignored){}}
        return result;
    }
    JSONObject create(JSONObject input) throws Exception {
        int target=input.getInt("target_trials");String name=input.optString("name").trim(),setup=input.optString("setup_notes").trim();
        if(target<1||target>500||name.isEmpty()||name.length()>80||setup.isEmpty()||setup.length()>2000||!input.optBoolean("fixed_mount_confirmed"))throw new IOException("Enter a name, 1–500 trials and the fixed-mount setup confirmation");
        JSONObject s=new JSONObject();s.put("session_id","field_"+UUID.randomUUID());s.put("name",name);s.put("target_trials",target);
        s.put("created_at_utc",Instant.now().toString());s.put("setup_notes",setup);s.put("fixed_mount_confirmed",true);
        s.put("collection_role","field_evaluation");s.put("model_policy","First successful inspection locks model hashes, thresholds and implementation for this session");
        s.put("inspection_profile_id",JSONObject.NULL);s.put("inspection_profile",JSONObject.NULL);
        String mode=input.optString("capture_mode","connected");
        if(!Arrays.asList("connected","offline_40").contains(mode))throw new IOException("Invalid capture mode");
        s.put("capture_mode",mode);
        if("offline_40".equals(mode)){
            if(target!=OfflineFieldPlan.COUNT||!input.optBoolean("plan_conditions_confirmed"))throw new IOException("Confirm the 40-photo order and known conditions");
            JSONArray plan=new JSONArray();
            for(int i=0;i<OfflineFieldPlan.COUNT;i++)plan.put(new JSONObject().put("specimen_id",OfflineFieldPlan.specimenId(i)).put("pad_id",OfflineFieldPlan.padId(i)).put("material",OfflineFieldPlan.material(i)).put("copy_id","A").put("condition",OfflineFieldPlan.condition(i)).put("source_trial_index",OfflineFieldPlan.sourceTrial(i)).put("repeat_index",OfflineFieldPlan.repeat(i)));
            s.put("capture_plan_id",OfflineFieldPlan.ID);s.put("capture_plan",plan);s.put("plan_conditions_confirmed",true);
            s.put("analysis_policy","Offline originals only; no automatic inference or live server connection. Analyse the exported ZIP later.");
        }
        s.put("annotation_policy","Human visual reviews are not reference boxes/masks or quantitative accuracy measurements");
        write(sessionFile(s.getString("session_id")),s);return s;
    }
    List<JSONObject> rows(String sessionId) throws Exception {
        List<JSONObject> rows=new ArrayList<>();File[] dirs=captures.listFiles();
        if(dirs!=null)for(File dir:dirs)if(dir.getName().startsWith("cap_")){
            JSONObject m=read(new File(dir,"metadata.json"));
            if("field_evaluation".equals(m.optString("collection_role"))&&(sessionId==null||sessionId.equals(m.optString("evaluation_session_id"))))rows.add(m);
        }
        rows.sort(Comparator.comparing(m->m.optString("captured_at_utc")));return rows;
    }
    void prepareCapture(JSONObject m) throws Exception {
        JSONObject s=read(sessionFile(m.getString("evaluation_session_id")));int count=rows(s.getString("session_id")).size();
        if(count>=s.getInt("target_trials"))throw new IOException("This session has reached its target. Export it or start a new test.");
        JSONArray items=m.getJSONArray("actual_items");if(items.length()!=m.getInt("actual_target_count")||items.length()>3)throw new IOException("Check the actual specimen count");
        Set<String> ids=new HashSet<>();
        for(int i=0;i<items.length();i++){
            JSONObject item=items.getJSONObject(i);String id=item.optString("specimen_id");
            if(id.isEmpty()||id.length()>80||!ids.add(id)||item.optString("material").trim().isEmpty()||item.optString("pad_id").trim().isEmpty())throw new IOException("Give every physical pad a unique ID, design and material");
            if(!Arrays.asList("intact","damaged","unknown").contains(item.optString("condition")))throw new IOException("Record each specimen's condition before analysis");
        }
        if(!m.optBoolean("actual_items_confirmed"))throw new IOException("Confirm the actual items before taking the trial photo");
        m.put("capture_mode",s.optString("capture_mode","connected"));
        if("offline_40".equals(s.optString("capture_mode"))){
            JSONObject expected=s.getJSONArray("capture_plan").getJSONObject(count);
            if(items.length()!=1)throw new IOException("This plan needs one specimen per photo");
            for(String key:new String[]{"specimen_id","pad_id","material","copy_id"})if(!expected.getString(key).equals(items.getJSONObject(0).optString(key)))throw new IOException("Use the specimen shown for this planned trial");
            m.put("capture_plan_id",s.getString("capture_plan_id"));m.put("planned_item",expected);m.put("source_trial_index",expected.getInt("source_trial_index"));m.put("repeat_index",expected.getInt("repeat_index"));
            m.put("condition_source","Operator confirmed before capture; planned conditions may be corrected by the operator");
        }
        m.put("schema_version",2);m.put("trial_index",count+1);m.put("trial_id",s.getString("session_id")+String.format(Locale.ROOT,"-%03d",count+1));
        m.put("evaluation_session",s);m.put("collection_role","field_evaluation");m.put("outcome","not_evaluated");
        m.put("prediction_status","not_requested");m.put("inspection_status","pending");m.put("inclusion","include");
        m.put("stage_review",new JSONObject().put("detection","not_reviewed").put("segmentation","not_reviewed").put("damage","not_reviewed"));
    }
    JSONObject inspect(String captureId,Transport transport) throws Exception {
        File dir=captureDir(captureId);JSONObject m=read(new File(dir,"metadata.json"));
        if(!"field_evaluation".equals(m.optString("collection_role")))throw new IOException("This is not a field-test capture");
        // Preserve a successful first result. Reopening a trial does not run a changed model.
        if("ok".equals(m.optString("inspection_status")))return inspectionView(m,dir);
        JSONObject s=read(sessionFile(m.getString("evaluation_session_id")));
        if("offline_40".equals(s.optString("capture_mode")))throw new IOException("Offline capture test: export this ZIP for later analysis. No server request was made.");
        try {
            byte[] original=Files.readAllBytes(new File(dir,"image.jpg").toPath());String hash=sha(original);
            if(!hash.equals(m.getString("image_sha256")))throw new IOException("Saved photo hash mismatch");
            JSONObject q=new JSONObject().put("request_id",captureId).put("image_base64",Base64.encodeToString(original,Base64.NO_WRAP));
            if(!s.isNull("inspection_profile_id"))q.put("expected_profile_id",s.getString("inspection_profile_id"));
            JSONObject r=transport.inspect(q);validateInspection(r,m,s);
            String overlay=r.optString("overlay_jpeg_base64");
            if(overlay.isEmpty())throw new IOException("Inspection returned no review overlay");
            byte[] shown=Base64.decode(overlay,Base64.DEFAULT);if(shown.length<4||(shown[0]&255)!=255||(shown[1]&255)!=216)throw new IOException("Invalid overlay JPEG");
            r.remove("overlay_jpeg_base64");r.put("overlay_path","overlays/"+captureId+".jpg");r.put("overlay_sha256",sha(shown));
            write(new File(dir,"overlay.jpg"),shown);write(new File(dir,"inspection.json"),r);
            if(s.isNull("inspection_profile_id")){
                s.put("inspection_profile_id",r.getString("inspection_profile_id"));s.put("inspection_profile",r.getJSONObject("inspection_profile"));write(sessionFile(s.getString("session_id")),s);
            }
            m.put("inspection_status","ok");m.remove("inspection_error");m.put("inspection_profile_id",r.getString("inspection_profile_id"));
            m.put("inspection_path","inspections/"+captureId+".json");m.put("inspection_sha256",sha(Files.readAllBytes(new File(dir,"inspection.json").toPath())));
            m.put("overlay_path",r.getString("overlay_path"));m.put("overlay_sha256",r.getString("overlay_sha256"));
            m.put("inspection_summary",r.getJSONObject("summary"));m.put("inspection_model",r.getJSONObject("model"));
            m.put("inspection_seconds",r.optDouble("inference_seconds",0));
        }catch(Exception e){m.put("inspection_status","unavailable");m.put("inspection_error",e.getMessage()==null?"Inspection unavailable":e.getMessage());}
        JSONArray attempts=m.optJSONArray("inspection_attempts");if(attempts==null)attempts=new JSONArray();
        attempts.put(new JSONObject().put("at_utc",Instant.now().toString()).put("status",m.getString("inspection_status")).put("error",m.optString("inspection_error")));
        m.put("inspection_attempts",attempts);write(new File(dir,"metadata.json"),m);return inspectionView(m,dir);
    }
    static void validateInspection(JSONObject r,JSONObject m,JSONObject session) throws Exception {
        if(!"ok".equals(r.optString("status"))||!m.getString("capture_id").equals(r.optString("request_id"))||!m.getString("image_sha256").equals(r.optString("image_sha256"))||r.optInt("width")!=m.getInt("width")||r.optInt("height")!=m.getInt("height"))throw new IOException("Inspection does not match the saved original photo");
        String id=r.optString("inspection_profile_id");if(!id.matches("[a-f0-9]{64}")||(!session.isNull("inspection_profile_id")&&!session.getString("inspection_profile_id").equals(id)))throw new IOException("Model or threshold changed; create a new test session");
        JSONObject profile=r.getJSONObject("inspection_profile"),model=r.getJSONObject("model");
        for(String key:new String[]{"detector_sha256","segmenter_sha256","damage_model_sha256"})if(!model.optString(key).matches("[a-f0-9]{64}")||!model.getString(key).equals(profile.getString(key)))throw new IOException("Missing or inconsistent three-stage model identity");
        JSONObject settings=r.getJSONObject("settings");
        for(String key:new String[]{"detector_confidence","segmentation_threshold"})if(settings.getDouble(key)!=profile.getDouble(key))throw new IOException("Threshold differs from the locked inspection profile");
        if(!String.valueOf(model.opt("damage_threshold")).equals(String.valueOf(profile.opt("damage_threshold"))))throw new IOException("Surface threshold differs from the locked inspection profile");
        JSONArray stages=r.getJSONObject("summary").getJSONArray("stages");
        if(stages.length()!=3||!"detection".equals(stages.getString(0))||!"contact_segmentation".equals(stages.getString(1))||!"surface_damage".equals(stages.getString(2)))throw new IOException("All three inspection stages are required");
        r.getJSONArray("objects");
    }
    JSONObject inspectionView(JSONObject m,File dir) throws Exception {
        JSONObject view=new JSONObject().put("capture",m);
        if("ok".equals(m.optString("inspection_status")))view.put("inspection",read(new File(dir,"inspection.json")));
        return view;
    }
    JSONObject review(String id,JSONObject input) throws Exception {
        File file=new File(captureDir(id),"metadata.json");JSONObject m=read(file);
        if(!"field_evaluation".equals(m.optString("collection_role")))throw new IOException("Not a field-test record");
        JSONObject labels=input.getJSONObject("stage_review");
        String[][] allowed={{"correct","missed","false_positive","both","duplicate","unsure","not_evaluated"},{"good","partial","poor","unsure","not_evaluated","not_applicable"},{"correct","incorrect","unsure","not_evaluated","not_applicable"}};
        int i=0;for(String key:new String[]{"detection","segmentation","damage"}){
            String value=labels.getString(key);if(!Arrays.asList(allowed[i++]).contains(value))throw new IOException("Invalid stage review");
            if(!"ok".equals(m.optString("inspection_status"))&&!"not_evaluated".equals(value))throw new IOException("No model result is available; keep all stages Not evaluated");
        }
        if("ok".equals(m.optString("inspection_status"))){
            JSONObject summary=m.getJSONObject("inspection_summary");
            if("correct".equals(labels.getString("detection"))&&summary.getInt("pads")!=m.getInt("actual_target_count"))throw new IOException("The pad counts differ; review the miss or extra detection");
            if("good".equals(labels.getString("segmentation"))&&summary.getInt("pads")==0)throw new IOException("No masks were produced; choose Not evaluated or Not applicable");
            if(Arrays.asList("correct","incorrect").contains(labels.getString("damage"))){
                JSONArray items=m.getJSONArray("actual_items");for(int j=0;j<items.length();j++)if("unknown".equals(items.getJSONObject(j).getString("condition")))throw new IOException("The actual condition is unknown; use Unsure for the surface-stage review");
            }
        }
        String inclusion=input.getString("inclusion"),reason=input.optString("exclusion_reason").trim();
        if(!Arrays.asList("include","exclude").contains(inclusion)||("exclude".equals(inclusion)&&reason.isEmpty()))throw new IOException("Give a reason when excluding a trial; its photo will remain in the export");
        if(input.optString("notes").length()>4000||reason.length()>1000)throw new IOException("Review note too long");
        m.put("stage_review",labels);m.put("reviewed_at_utc",Instant.now().toString());m.put("inclusion",inclusion);m.put("exclusion_reason",reason);m.put("review_notes",input.optString("notes"));
        write(file,m);return m;
    }
    private static void add(ZipOutputStream zip,String path,byte[] bytes) throws Exception {zip.putNextEntry(new ZipEntry(path));zip.write(bytes);zip.closeEntry();}
    private static String csv(Object value){return "\""+String.valueOf(value).replace("\"","\"\"")+"\"";}
    void exportSidecars(ZipOutputStream zip,String filter,List<JSONObject> exported) throws Exception {
        JSONArray savedSessions=new JSONArray();Set<String> used=new HashSet<>();
        StringBuilder csv=new StringBuilder("capture_id,session_id,trial_index,actual_target_count,specimens,conditions,inspection_status,profile_id,pads_detected,detection_review,segmentation_review,damage_review,inclusion,exclusion_reason,inspection_path,overlay_path\n");
        int attempts=0,scored=0,excluded=0,reviewed=0;
        for(JSONObject m:exported)if("field_evaluation".equals(m.optString("collection_role"))){
            attempts++;String id=m.getString("capture_id"),sid=m.getString("evaluation_session_id");used.add(sid);
            if("exclude".equals(m.optString("inclusion")))excluded++;
            if(m.has("reviewed_at_utc"))reviewed++;
            JSONObject r=m.optJSONObject("stage_review");if(r==null)r=new JSONObject();
            StringJoiner specimens=new StringJoiner(";"),conditions=new StringJoiner(";");JSONArray items=m.getJSONArray("actual_items");
            for(int i=0;i<items.length();i++){specimens.add(items.getJSONObject(i).getString("specimen_id"));conditions.add(items.getJSONObject(i).getString("condition"));}
            if("ok".equals(m.optString("inspection_status"))){
                File dir=captureDir(id);byte[] result=Files.readAllBytes(new File(dir,"inspection.json").toPath()),overlay=Files.readAllBytes(new File(dir,"overlay.jpg").toPath());
                if(!sha(result).equals(m.getString("inspection_sha256"))||!sha(overlay).equals(m.getString("overlay_sha256")))throw new IOException("Inspection export hash mismatch");
                add(zip,m.getString("inspection_path"),result);add(zip,m.getString("overlay_path"),overlay);scored++;
            }
            JSONObject summary=m.optJSONObject("inspection_summary");
            Object[] values={id,sid,m.getInt("trial_index"),items.length(),specimens,conditions,m.optString("inspection_status"),m.optString("inspection_profile_id"),summary==null?"":summary.optInt("pads"),r.optString("detection"),r.optString("segmentation"),r.optString("damage"),m.optString("inclusion"),m.optString("exclusion_reason"),m.optString("inspection_path"),m.optString("overlay_path")};
            for(int i=0;i<values.length;i++){if(i>0)csv.append(',');csv.append(csv(values[i]));}csv.append('\n');
        }
        JSONArray existing=sessions();for(int i=0;i<existing.length();i++){JSONObject s=existing.getJSONObject(i);if(used.contains(s.getString("session_id"))||(filter!=null&&filter.equals(s.getString("session_id"))))savedSessions.put(s);}
        add(zip,"evaluation_sessions.json",savedSessions.toString(2).getBytes(StandardCharsets.UTF_8));add(zip,"evaluation_manifest.csv",csv.toString().getBytes(StandardCharsets.UTF_8));
        JSONObject summary=new JSONObject().put("saved_trials",attempts).put("inspected_trials",scored).put("unscored_trials",attempts-scored).put("excluded_but_preserved",excluded).put("visually_reviewed",reviewed).put("quantitative_accuracy",JSONObject.NULL).put("note","Visual ratings are subjective. Detection precision/recall and mask IoU need independent reference annotations; these exports contain predictions, not ground truth. Repeated views of a specimen are not independent specimens.");
        add(zip,"evaluation_summary.json",summary.toString(2).getBytes(StandardCharsets.UTF_8));
    }
}
