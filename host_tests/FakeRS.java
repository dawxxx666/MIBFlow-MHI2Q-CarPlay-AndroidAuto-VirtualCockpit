public class FakeRS extends com.luka.carplay.rgd.RendererServer {
  public static boolean frame = false;
  public boolean connect() { return true; } public boolean isReady() { return true; }
  public boolean isFrameReady() { return frame; } public boolean sendClear() { return true; } }
