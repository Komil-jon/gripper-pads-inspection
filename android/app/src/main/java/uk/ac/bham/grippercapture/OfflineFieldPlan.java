package uk.ac.bham.grippercapture;

/** Fixed physical-specimen order; repeated views keep the same specimen ID. */
final class OfflineFieldPlan {
    static final String ID="lower_camera_40_v1";
    static final int COUNT=40;
    static int sourceTrial(int index) {
        if(index<0||index>=COUNT)throw new IllegalArgumentException("Offline trial outside 1–40");
        return index<34?index+4:(index-34)/2+1;
    }
    static int repeat(int index){sourceTrial(index);return index<34?1:(index-34)%2+1;}
    static String prefix(int index){int n=sourceTrial(index);return n<=9?"PLA":n<=19?"RESIN":n<=27?"FLEX80":"FLEX";}
    static String padId(int index){int n=sourceTrial(index);return String.format(java.util.Locale.ROOT,"P%02d",n<=9?n:n<=19?n-9:n<=27?n-19:n-27);}
    static String specimenId(int index){return prefix(index)+"-"+padId(index)+"-A";}
    static String material(int index){switch(prefix(index)){case "PLA":return "PLA";case "RESIN":return "Grey resin";case "FLEX80":return "Flexible 80A v2";default:return "Flexible 50A";}}
    static String condition(int index){return "FLEX80".equals(prefix(index))&&sourceTrial(index)<=22?"damaged":"intact";}
}
