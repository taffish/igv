import org.igv.prefs.PreferencesManager;
import org.igv.ui.Main;

/** Keep IGV's cache and log paths, but let it save only a working copy of the preferences. */
public final class TafIgv {
    public static void main(String[] args) {
        PreferencesManager.setPrefsFile(System.getProperty("taffish.preferences"));
        Main.main(args);
    }
}
