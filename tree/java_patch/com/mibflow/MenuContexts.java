package com.mibflow;

import com.luka.carplay.framework.Log;

import de.audi.atip.base.IFrameworkAccess;

import org.dsi.ifc.displaymanagement.DSIDisplayManagement;
import org.dsi.ifc.displaymanagement.DisplayContext;
import org.osgi.framework.BundleContext;
import org.osgi.framework.ServiceReference;

/** Compare-and-swap re-declaration of one display context's layer list (Quick Menu plane 98). */
public final class MenuContexts {
    private MenuContexts() { }

    private static boolean same(int[] a, int[] b) {
        if (a == null || b == null || a.length != b.length) return false;
        for (int i = 0; i < a.length; i++) if (a[i] != b[i]) return false;
        return true;
    }

    public static boolean replace(IFrameworkAccess fw, DisplayContext[] dc, int ctx, int[] expected, int[] layers) {
        if (fw == null || dc == null || ctx < 0 || ctx >= dc.length || dc[ctx] == null || layers == null) return false;
        if (!same(dc[ctx].getDisplayableList(), expected)) {
            Log.w("MIBFlowMenu", "context CAS refused: foreign layers");
            return false;
        }
        if (same(expected, layers)) return true;
        int[] copy = new int[layers.length];
        System.arraycopy(layers, 0, copy, 0, layers.length);
        DisplayContext next = new DisplayContext(ctx, copy);
        BundleContext bc = null;
        ServiceReference ref = null;
        try {
            bc = fw.getBundleCxt();
            if (bc == null) return false;
            ref = bc.getServiceReference("org.dsi.ifc.displaymanagement.DSIDisplayManagement");
            if (ref == null) return false;
            Object svc = bc.getService(ref);
            if (!(svc instanceof DSIDisplayManagement)) return false;
            ((DSIDisplayManagement) svc).declareContexts(new DisplayContext[] { next });
            dc[ctx] = next;
            return true;
        } catch (Throwable t) {
            Log.w("MIBFlowMenu", "context declaration failed: " + t);
            return false;
        } finally {
            if (bc != null && ref != null) {
                try { bc.ungetService(ref); } catch (Throwable ignored) { }
            }
        }
    }
}
