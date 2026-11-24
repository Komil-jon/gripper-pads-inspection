package uk.ac.bham.grippercapture;
public class OfflineFieldPlanTest {
    public static void main(String[] args){
        java.util.Set<String> ids=new java.util.HashSet<>();int damaged=0;
        for(int i=0;i<40;i++){
            ids.add(OfflineFieldPlan.specimenId(i));
            if("damaged".equals(OfflineFieldPlan.condition(i))){damaged++;if(i<16||i>18)throw new AssertionError("Wrong damage position");}
            System.out.println(OfflineFieldPlan.specimenId(i)+","+OfflineFieldPlan.padId(i)+","+OfflineFieldPlan.material(i)+","+OfflineFieldPlan.condition(i)+","+OfflineFieldPlan.sourceTrial(i)+","+OfflineFieldPlan.repeat(i));
        }
        if(ids.size()!=37||damaged!=3)throw new AssertionError("Expected 37 physical specimens and 3 damaged");
        try{OfflineFieldPlan.sourceTrial(40);throw new AssertionError("Must stop at 40");}catch(IllegalArgumentException expected){}
    }
}
