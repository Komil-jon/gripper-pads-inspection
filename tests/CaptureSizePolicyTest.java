import uk.ac.bham.grippercapture.CaptureSizePolicy;
public final class CaptureSizePolicyTest {
    private static void check(boolean value){if(!value)throw new AssertionError("Camera size contract failed");}
    public static void main(String[] args){
        check(CaptureSizePolicy.acceptable(4000,3000));check(CaptureSizePolicy.acceptable(4080,3060));
        check(!CaptureSizePolicy.acceptable(1920,1080));check(!CaptureSizePolicy.acceptable(3264,2448));
        check(!CaptureSizePolicy.acceptable(8000,6000));check(!CaptureSizePolicy.acceptable(4000,2250));
        check(CaptureSizePolicy.exactOutput(3000,4000));check(!CaptureSizePolicy.exactOutput(4000,3000));
        System.out.println("PASS: 12 MP native-mode requirement, 3:4 portrait output, no low-resolution/upscaled substitute.");
    }
}
