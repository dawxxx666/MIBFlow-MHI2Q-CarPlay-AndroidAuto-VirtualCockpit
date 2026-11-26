public class FakeCS extends de.audi.tghu.navi.app.cluster.ClusterService {
  public static java.util.List calls = new java.util.ArrayList(); public static boolean boom=false;
  public FakeCS() { super(null,null,null,null,null,null); }
  public void setKDKVisibility(boolean b) { if (boom) throw new RuntimeException("boom"); calls.add(Boolean.valueOf(b)); } }
