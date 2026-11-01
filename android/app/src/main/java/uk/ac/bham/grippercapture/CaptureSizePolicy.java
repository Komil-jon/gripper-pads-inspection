package uk.ac.bham.grippercapture;

/** Exact output contract: no synthetic upscaling, no aspect-ratio cropping. */
public final class CaptureSizePolicy {
    public static final int WIDTH=3000, HEIGHT=4000;
    public static boolean acceptable(int width,int height) {
        long pixels=(long)width*height;
        int wide=Math.max(width,height),shortSide=Math.min(width,height);
        return (long)wide*3==(long)shortSide*4 && pixels>=12_000_000 && pixels<=13_500_000;
    }
    public static boolean exactOutput(int width,int height){return width==WIDTH&&height==HEIGHT;}
    private CaptureSizePolicy(){}
}
