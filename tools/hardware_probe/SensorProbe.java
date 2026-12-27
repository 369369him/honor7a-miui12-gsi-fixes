import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Timer;
import java.util.TimerTask;

/**
 * Root app_process helper for hardware diagnostics on Honor 7A / MIUI12 GSI.
 * Uses reflection only so it can be compiled without android.jar.
 *
 * Usage:
 *   app_process /system/bin SensorProbe list
 *   app_process /system/bin SensorProbe monitor <seconds> [type,type,...]
 */
public class SensorProbe {
    static Object sensorManager;
    static Class<?> listenerClass;
    static Object listener;

    static Object invoke(Object target, String name, Class<?>[] types, Object... args) throws Exception {
        Method m = target.getClass().getMethod(name, types);
        m.setAccessible(true);
        return m.invoke(target, args);
    }

    static void dumpThrow(Throwable t) {
        while (t != null) {
            System.out.println("ERROR " + t);
            StackTraceElement[] st = t.getStackTrace();
            for (int i = 0; i < Math.min(10, st.length); i++) System.out.println("  at " + st[i]);
            t = t.getCause();
        }
    }

    static Object getSensor(int type) throws Exception {
        return invoke(sensorManager, "getDefaultSensor", new Class<?>[]{int.class}, type);
    }

    static String describe(Object sensor) throws Exception {
        Class<?> c = sensor.getClass();
        int type = (Integer) invoke(sensor, "getType", new Class<?>[]{});
        String name = String.valueOf(invoke(sensor, "getName", new Class<?>[]{}));
        String vendor = String.valueOf(invoke(sensor, "getVendor", new Class<?>[]{}));
        int version = (Integer) invoke(sensor, "getVersion", new Class<?>[]{});
        float maxRange = (Float) invoke(sensor, "getMaximumRange", new Class<?>[]{});
        float resolution = (Float) invoke(sensor, "getResolution", new Class<?>[]{});
        float power = (Float) invoke(sensor, "getPower", new Class<?>[]{});
        int minDelay = (Integer) invoke(sensor, "getMinDelay", new Class<?>[]{});
        return String.format(Locale.US,
                "type=%d name=%s vendor=%s version=%d maxRange=%.3f resolution=%.6f power=%.3f minDelay=%d",
                type, name, vendor, version, maxRange, resolution, power, minDelay);
    }

    static void listSensors() throws Exception {
        List<?> all = (List<?>) invoke(sensorManager, "getSensorList", new Class<?>[]{int.class}, -1);
        System.out.println("getSensorList(-1) count=" + all.size());
        for (Object s : all) {
            System.out.println("SENSOR " + describe(s));
        }
        int[] types = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36};
        for (int type : types) {
            Object s = getSensor(type);
            System.out.println("DEFAULT type=" + type + " -> " + (s == null ? "null" : describe(s)));
        }
    }

    static void monitor(int seconds, String typeList) throws Exception {
        int[] types = {1, 5, 8, 17, 19};
        if (typeList != null && typeList.length() > 0) {
            String[] parts = typeList.split(",");
            types = new int[parts.length];
            for (int i = 0; i < parts.length; i++) types[i] = Integer.parseInt(parts[i].trim());
        }
        listenerClass = Class.forName("android.hardware.SensorEventListener");
        InvocationHandler handler = new InvocationHandler() {
            public Object invoke(Object proxy, Method method, Object[] args) {
                try {
                    String methodName = method.getName();
                    if (methodName.equals("hashCode")) return System.identityHashCode(proxy);
                    if (methodName.equals("equals")) return proxy == (args == null ? null : args[0]);
                    if (methodName.equals("toString")) return "SensorProbeListener@" + Integer.toHexString(System.identityHashCode(proxy));
                    if (method.getName().equals("onSensorChanged") && args != null && args.length == 1) {
                        Object ev = args[0];
                        Class<?> ec = ev.getClass();
                        float[] values = (float[]) ec.getField("values").get(ev);
                        Object sensor = ec.getField("sensor").get(ev);
                        long ts = ec.getField("timestamp").getLong(ev);
                        int type = (Integer) SensorProbe.invoke(sensor, "getType", new Class<?>[]{});
                        String name = String.valueOf(SensorProbe.invoke(sensor, "getName", new Class<?>[]{}));
                        System.out.printf(Locale.US, "EVENT type=%d t=%.3f name=%s values=%s%n",
                                type, ts / 1e9, name, Arrays.toString(values));
                    }
                } catch (Throwable t) {
                    System.out.println("CALLBACK_ERROR " + t);
                }
                return null;
            }
        };
        listener = Proxy.newProxyInstance(listenerClass.getClassLoader(), new Class<?>[]{listenerClass}, handler);
        Class<?> sensorClass = Class.forName("android.hardware.Sensor");
        Method register = sensorManager.getClass().getMethod("registerListener", listenerClass, sensorClass, int.class);
        register.setAccessible(true);
        for (int type : types) {
            Object s = getSensor(type);
            if (s == null) {
                System.out.println("MISSING type=" + type);
                continue;
            }
            System.out.println("REGISTER " + describe(s));
            int delayUs = (type == 5 || type == 8) ? 200000 : 20000;
            try {
                Object ok = register.invoke(sensorManager, listener, s, delayUs);
                System.out.println("REGISTER_RESULT type=" + type + " ok=" + ok);
            } catch (Throwable t) {
                System.out.println("REGISTER_FAILED type=" + type + " " + t.getCause());
            }
        }
        System.out.flush();
        new Timer(true).schedule(new TimerTask() {
            public void run() {
                try {
                    Method unregister = sensorManager.getClass().getMethod("unregisterListener", listenerClass);
                    unregister.setAccessible(true);
                    unregister.invoke(sensorManager, listener);
                } catch (Throwable t) {
                    System.out.println("UNREGISTER_ERROR " + t);
                }
                System.out.println("DONE");
                System.out.flush();
                Runtime.getRuntime().halt(0);
            }
        }, seconds * 1000L);
        Class<?> looper = Class.forName("android.os.Looper");
        Method loop = looper.getMethod("loop");
        loop.invoke(null);
    }

    public static void main(String[] args) {
        try {
            Class<?> looper = Class.forName("android.os.Looper");
            Method pml = looper.getDeclaredMethod("prepareMainLooper");
            pml.setAccessible(true);
            pml.invoke(null);
            Class<?> at = Class.forName("android.app.ActivityThread");
            Method sm = at.getDeclaredMethod("systemMain");
            sm.setAccessible(true);
            Object thread = sm.invoke(null);
            Method gc = at.getDeclaredMethod("getSystemContext");
            gc.setAccessible(true);
            Object ctx = gc.invoke(thread);
            sensorManager = invoke(ctx, "getSystemService", new Class<?>[]{String.class}, "sensor");
            System.out.println("sensorManager=" + sensorManager);
            String mode = args.length > 0 ? args[0] : "list";
            if (mode.equals("list")) {
                listSensors();
            } else if (mode.equals("monitor")) {
                int seconds = args.length > 1 ? Integer.parseInt(args[1]) : 15;
                monitor(seconds, args.length > 2 ? args[2] : null);
            } else {
                System.out.println("Unknown mode " + mode);
            }
        } catch (Throwable t) {
            dumpThrow(t);
        }
    }
}
