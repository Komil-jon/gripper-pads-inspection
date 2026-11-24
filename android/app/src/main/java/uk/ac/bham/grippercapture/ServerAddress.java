package uk.ac.bham.grippercapture;
import java.io.IOException;
import java.net.URI;
import java.util.Locale;
import javax.net.ssl.SSLException;

/** Address validation shared by health checks and inference, without TLS fallback. */
public final class ServerAddress {
    private ServerAddress() {}
    public static String normalize(String input) throws IOException {
        try {
            String text=input.trim();
            boolean implicit=!text.contains("://");
            if(implicit)text="http://"+text;
            URI u=new URI(text);String scheme=u.getScheme(),host=u.getHost();
            if(host==null||host.isEmpty()||!("http".equalsIgnoreCase(scheme)||"https".equalsIgnoreCase(scheme))||u.getUserInfo()!=null||u.getRawQuery()!=null||u.getRawFragment()!=null||!(u.getPath()==null||u.getPath().matches("/*"))||u.getPort()>65535||u.getPort()==0)throw new Exception();
            if(implicit&&!isLocal(host))throw new IOException("Include https:// for a server outside your local network.");
            int port=implicit&&u.getPort()<0?8766:u.getPort();
            return new URI(scheme.toLowerCase(Locale.ROOT),null,host,port,null,null,null).toASCIIString();
        }catch(IOException e){throw e;}catch(Exception e){throw new IOException("Use the Mac address, for example http://192.168.1.20:8766, without /predict or /inspect.");}
    }
    private static boolean isLocal(String host) {
        String h=host.toLowerCase(Locale.ROOT);
        if(h.equals("localhost")||h.equals("[::1]")||h.endsWith(".local"))return true;
        String[] parts=h.split("\\.");if(parts.length!=4)return false;
        try{int[] n=new int[4];for(int i=0;i<4;i++){n[i]=Integer.parseInt(parts[i]);if(n[i]<0||n[i]>255)return false;}
            return n[0]==10||n[0]==127||(n[0]==192&&n[1]==168)||(n[0]==172&&n[1]>=16&&n[1]<=31)||(n[0]==169&&n[1]==254);
        }catch(NumberFormatException e){return false;}
    }
    public static String localHttpAlternative(String input) {
        try{URI u=new URI(input.trim());if("https".equalsIgnoreCase(u.getScheme())&&isLocal(u.getHost())&&u.getPort()==8766)
            return new URI("http",null,u.getHost(),8766,null,null,null).toASCIIString();
        }catch(Exception ignored){}return "";
    }
    public static String explain(String base,Exception error) {
        String message=error.getMessage()==null?error.getClass().getSimpleName():error.getMessage();
        boolean tls=false;for(Throwable e=error;e!=null;e=e.getCause())if(e instanceof SSLException)tls=true;
        String lower=message.toLowerCase(Locale.ROOT);
        if(tls&&(lower.contains("packet header")||lower.contains("record")||lower.contains("wrong version")||lower.contains("plaintext"))) {
            String http=localHttpAlternative(base);
            if(!http.isEmpty())return "HTTPS was used with the local HTTP server. In Setup use "+http+" and the same token. No prediction was made.";
        }
        if(tls)return "HTTPS connection failed: "+message+". Check the server scheme and certificate; HTTPS verification remains enabled.";
        return message;
    }
}
