import java.io.IOException;
import javax.net.ssl.SSLException;
import uk.ac.bham.grippercapture.ServerAddress;

/** Run with javac/java; no Android device or dependencies needed. */
public final class ServerAddressTest {
    static void equal(String a,String b){if(!a.equals(b))throw new AssertionError(a+" != "+b);}
    static void reject(String text){try{ServerAddress.normalize(text);throw new AssertionError("Accepted "+text);}catch(IOException expected){}}
    public static void main(String[] args)throws Exception {
        equal(ServerAddress.normalize(" 192.168.1.20 "),"http://192.168.1.20:8766");
        equal(ServerAddress.normalize("10.0.0.5:8766"),"http://10.0.0.5:8766");
        equal(ServerAddress.normalize("macbook.local"),"http://macbook.local:8766");
        equal(ServerAddress.normalize("http://192.168.1.20:8766///"),"http://192.168.1.20:8766");
        equal(ServerAddress.normalize("https://192.168.1.20:8766"),"https://192.168.1.20:8766");
        equal(ServerAddress.normalize("https://example.com"),"https://example.com");
        for(String input:new String[]{"","example.com","ftp://192.168.1.20","http://u:p@192.168.1.20","http://192.168.1.20/predict","http://192.168.1.20?token=x","http://192.168.1.20#x","http://192.168.1.20:70000","http://192.168.1.20:0"})reject(input);
        equal(ServerAddress.localHttpAlternative("https://192.168.1.20:8766"),"http://192.168.1.20:8766");
        equal(ServerAddress.localHttpAlternative("https://example.com:8766"),"");
        equal(ServerAddress.localHttpAlternative("https://192.168.1.20:443"),"");
        String message=ServerAddress.explain("https://192.168.1.20:8766",new SSLException("Unable to parse TLS packet header"));
        if(!message.contains("http://192.168.1.20:8766"))throw new AssertionError(message);
        message=ServerAddress.explain("https://example.com",new SSLException("certificate validation failed"));
        if(!message.contains("verification remains enabled"))throw new AssertionError(message);
        System.out.println("PASS: address normalization, rejection, no automatic downgrade, TLS mismatch guidance.");
    }
}
