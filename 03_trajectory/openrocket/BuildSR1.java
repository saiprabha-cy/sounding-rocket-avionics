// Builds the SR-1 rocket with the OpenRocket core API, simulates it, saves SR1_Kestrel.ork and prints/export results.
// Run (needs OpenRocket jar and a JDK 17+):   java -cp OpenRocket-23.09.jar BuildSR1.java <props> <out.ork> <out_dir>
import com.google.inject.*;
import java.io.*;
import java.util.*;
import net.sf.openrocket.startup.*;
import net.sf.openrocket.plugin.PluginModule;
import net.sf.openrocket.document.*;
import net.sf.openrocket.rocketcomponent.*;
import net.sf.openrocket.material.Material;
import net.sf.openrocket.motor.*;
import net.sf.openrocket.file.motor.GeneralMotorLoader;
import net.sf.openrocket.file.GeneralRocketSaver;
import net.sf.openrocket.simulation.*;
import net.sf.openrocket.rocketcomponent.position.AxialMethod;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import java.lang.reflect.*;
import net.sf.openrocket.gui.scalefigure.*;
import net.sf.openrocket.gui.plot.*;

public class BuildSR1 {
  static Properties p = new Properties();
  static double d(String k) { return Double.parseDouble(p.getProperty(k)); }

  public static void main(String[] a) throws Exception {
    if (System.getenv("DISPLAY") == null && System.getProperty("os.name").toLowerCase().contains("linux")) System.setProperty("java.awt.headless", "true");   // Windows/macOS/X11: normal AWT (needed for the design figure)
    p.load(new FileInputStream(a[0]));
    Application.setInjector(Guice.createInjector(new GuiModule(), new PluginModule()));
    OpenRocketDocument doc = OpenRocketDocumentFactory.createNewRocket();
    Rocket rocket = doc.getRocket(); rocket.setName("SR-1 Kestrel");
    AxialStage stage = rocket.getStage(0);
    Material glass = Material.newMaterial(Material.Type.BULK, "Fiberglass G10", d("RHO_G10"), true);
    Material alu = Material.newMaterial(Material.Type.BULK, "Aluminum 6061-T6", d("RHO_AL"), true);

    NoseCone nose = new NoseCone(Transition.Shape.OGIVE, d("NOSE_L"), d("R_OUT"));
    nose.setName("Nose cone (tangent ogive)"); nose.setShapeParameter(1.0); nose.setThickness(d("NOSE_T")); nose.setFilled(false);
    nose.setMaterial(glass); nose.setAftShoulderRadius(d("SHOULDER_R")); nose.setAftShoulderLength(d("SHOULDER_L")); nose.setAftShoulderThickness(0.002);
    nose.setFinish(ExternalComponent.Finish.SMOOTH);
    stage.addChild(nose);
    MassComponent payload = new MassComponent(0.20, 0.045, d("M_payload")); payload.setName("Payload 1 kg");
    payload.setAxialMethod(AxialMethod.TOP); payload.setAxialOffset(d("X_payload") - 0.10); nose.addChild(payload);

    BodyTube bt = new BodyTube(d("BODY_L"), d("R_OUT"), d("T_WALL")); bt.setName("Body tube"); bt.setMaterial(glass); bt.setFinish(ExternalComponent.Finish.SMOOTH);
    stage.addChild(bt);
    double top = d("TOP_OF_BODY");
    String[][] lump = {{"avionics", "Avionics bay + battery"}, {"recovery_main", "Main parachute pack"}, {"recovery_drogue", "Drogue pack"}, {"hardware_misc", "Hardware / wiring"}};
    for (String[] l : lump) {
      MassComponent mc = new MassComponent(0.10, 0.04, d("M_" + l[0])); mc.setName(l[1]);
      mc.setAxialMethod(AxialMethod.TOP); mc.setAxialOffset(d("X_" + l[0]) - 0.05 - top); bt.addChild(mc);
    }
    String[] bhn = {"BH1", "BH2", "BH3"};
    for (String b : bhn) {
      Bulkhead bh = new Bulkhead(); bh.setName("Bulkhead " + b); bh.setOuterRadius(d("R_IN")); bh.setLength(d(b + "_T")); bh.setMaterial(alu);
      bh.setAxialMethod(AxialMethod.TOP); bh.setAxialOffset(d(b + "_X") - top); bt.addChild(bh);
    }
    InnerTube mt = new InnerTube(); mt.setName("Motor mount tube"); mt.setOuterRadius(d("MT_OD") / 2); mt.setInnerRadius(d("MT_OD") / 2 - d("MT_T"));
    mt.setLength(d("MT_L")); mt.setMaterial(glass); mt.setAxialMethod(AxialMethod.BOTTOM); mt.setAxialOffset(0.0); mt.setMotorMount(true);
    bt.addChild(mt);
    for (String c : new String[] {"CR1", "CR2"}) {
      CenteringRing cr = new CenteringRing(); cr.setName("Centering ring " + c); cr.setOuterRadius(d("R_IN")); cr.setInnerRadius(d("MT_OD") / 2);
      cr.setLength(d("CR_T")); cr.setMaterial(glass); cr.setAxialMethod(AxialMethod.TOP); cr.setAxialOffset(d(c + "_X") - top); bt.addChild(cr);
    }
    TrapezoidFinSet fins = new TrapezoidFinSet((int) d("N_FINS"), d("FIN_ROOT"), d("FIN_TIP"), d("FIN_SWEEP"), d("FIN_SPAN"));
    fins.setName("Fins (4x trapezoid)"); fins.setThickness(d("FIN_T")); fins.setMaterial(glass); fins.setFinish(ExternalComponent.Finish.SMOOTH);
    fins.setAxialMethod(AxialMethod.BOTTOM); fins.setAxialOffset(0.0); bt.addChild(fins);

    // parachutes: diameter from Cd*A with Cd = 0.8 (drogue) / 1.0 (main)
    Parachute drogue = new Parachute(); drogue.setName("Drogue"); drogue.setCD(0.8); drogue.setDiameter(Math.sqrt(4 * d("CDA_DROGUE") / 0.8 / Math.PI));
    drogue.setAxialMethod(AxialMethod.TOP); drogue.setAxialOffset(d("X_recovery_drogue") - 0.05 - top); drogue.setMassOverridden(true); drogue.setOverrideMass(0.0); bt.addChild(drogue);
    Parachute main = new Parachute(); main.setName("Main"); main.setCD(1.0); main.setDiameter(Math.sqrt(4 * d("CDA_MAIN") / 1.0 / Math.PI));
    main.setAxialMethod(AxialMethod.TOP); main.setAxialOffset(d("X_recovery_main") + 0.05 - top); main.setMassOverridden(true); main.setOverrideMass(0.0); bt.addChild(main);
    drogue.getDeploymentConfigurations().getDefault().setDeployEvent(DeploymentConfiguration.DeployEvent.APOGEE); drogue.getDeploymentConfigurations().getDefault().setDeployDelay(0.5);
    main.getDeploymentConfigurations().getDefault().setDeployEvent(DeploymentConfiguration.DeployEvent.ALTITUDE); main.getDeploymentConfigurations().getDefault().setDeployAltitude(d("MAIN_ALT"));
    main.getDeploymentConfigurations().getDefault().setDeployDelay(0.5);

    // motor from the generated RASP file
    List<ThrustCurveMotor.Builder> mb = new GeneralMotorLoader().load(new FileInputStream(p.getProperty("MOTOR_ENG")), "capstone_K.eng");
    ThrustCurveMotor motor = mb.get(0).build();
    FlightConfigurationId fcid = new FlightConfigurationId();
    rocket.createFlightConfiguration(fcid); rocket.setSelectedConfiguration(fcid);
    MotorConfiguration mcfg = new MotorConfiguration(mt, fcid); mcfg.setMotor(motor); mcfg.setEjectionDelay(0.0); mcfg.setIgnitionEvent(IgnitionEvent.AUTOMATIC); mcfg.setIgnitionDelay(0.0);
    mt.setMotorConfig(mcfg, fcid);
    rocket.fireComponentChangeEvent(net.sf.openrocket.rocketcomponent.ComponentChangeEvent.MOTOR_CHANGE);
    rocket.getSelectedConfiguration().setName("SR1K");

    Simulation sim = new Simulation(rocket); sim.setName("Nominal: 4 m rail, 3 deg tilt, 3 m/s wind");
    sim.setFlightConfigurationId(fcid);
    SimulationOptions o = sim.getOptions();
    o.setLaunchRodLength(d("RAIL_L")); o.setLaunchRodAngle(Math.toRadians(d("TILT_DEG"))); o.setLaunchRodDirection(0.0);
    o.setWindSpeedAverage(d("WIND")); o.setWindSpeedDeviation(0.0); o.setWindDirection(Math.PI / 2);   // wind from east, rocket tilts to the east (same sense as RocketPy case)
    o.setLaunchAltitude(0.0); o.setLaunchLatitude(13.0); o.setLaunchLongitude(79.7); o.setTimeStep(0.01);
    doc.addSimulation(sim);
    sim.simulate();
    FlightData fd = sim.getSimulatedData();
    FlightDataBranch br = fd.getBranch(0);
    System.out.println("RESULT max_altitude_m=" + fd.getMaxAltitude());
    System.out.println("RESULT max_velocity_ms=" + fd.getMaxVelocity());
    System.out.println("RESULT max_mach=" + fd.getMaxMachNumber());
    System.out.println("RESULT max_acceleration_ms2=" + fd.getMaxAcceleration());
    System.out.println("RESULT time_to_apogee_s=" + fd.getTimeToApogee());
    System.out.println("RESULT flight_time_s=" + fd.getFlightTime());
    System.out.println("RESULT ground_hit_velocity_ms=" + fd.getGroundHitVelocity());
    System.out.println("RESULT launch_rod_velocity_ms=" + fd.getLaunchRodVelocity());
    System.out.println("RESULT liftoff_mass_kg=" + br.get(FlightDataType.TYPE_MASS).get(0));
    double stab = Double.NaN, cpv = Double.NaN; List<Double> sl = br.get(FlightDataType.TYPE_STABILITY), cl = br.get(FlightDataType.TYPE_CP_LOCATION);
    for (int i = 0; i < sl.size(); i++) if (!Double.isNaN(sl.get(i))) { stab = sl.get(i); cpv = cl.get(i); break; }
    System.out.println("RESULT stability_first_valid_cal=" + stab); System.out.println("RESULT cp_first_valid_m=" + cpv);
    List<Double> aoa = br.get(FlightDataType.TYPE_AOA), cgl = br.get(FlightDataType.TYPE_CG_LOCATION), tl = br.get(FlightDataType.TYPE_TIME);
    for (int i = 0; i < sl.size(); i++) if (!Double.isNaN(sl.get(i)) && Math.toDegrees(aoa.get(i)) < 1.0 && tl.get(i) > 0.5) {
      System.out.println("RESULT cp_low_aoa_m=" + cl.get(i)); System.out.println("RESULT cg_at_low_aoa_m=" + cgl.get(i));
      System.out.println("RESULT stability_low_aoa_cal=" + sl.get(i)); System.out.println("RESULT t_low_aoa_s=" + tl.get(i)); break; }
    System.out.println("RESULT cg_initial_m=" + br.get(FlightDataType.TYPE_CG_LOCATION).get(0));
    double qmax = 0; List<Double> vt = br.get(FlightDataType.TYPE_VELOCITY_TOTAL), pr = br.get(FlightDataType.TYPE_AIR_PRESSURE), tk = br.get(FlightDataType.TYPE_AIR_TEMPERATURE);
    for (int i = 0; i < vt.size(); i++) { double rho = pr.get(i) / (287.058 * tk.get(i)); qmax = Math.max(qmax, 0.5 * rho * vt.get(i) * vt.get(i)); }
    System.out.println("RESULT max_dynamic_pressure_Pa=" + qmax);
    System.out.println("RESULT drift_m=" + br.getLast(FlightDataType.TYPE_POSITION_XY));
    // CSV export
    List<Double> cd = br.get(FlightDataType.TYPE_DRAG_COEFF), t = br.get(FlightDataType.TYPE_TIME), z = br.get(FlightDataType.TYPE_ALTITUDE), v = br.get(FlightDataType.TYPE_VELOCITY_Z), m = br.get(FlightDataType.TYPE_MACH_NUMBER);
    try (PrintWriter w = new PrintWriter(a[2] + "/openrocket_export.csv")) {
      w.println("# Time (s),Altitude (m),Vertical velocity (m/s),Mach number,Cd,Stability (cal),AoA (deg),CP (m),CG (m)");
      for (int i = 0; i < t.size(); i += 2) w.println(t.get(i) + "," + z.get(i) + "," + v.get(i) + "," + m.get(i) + "," + cd.get(i) + "," + sl.get(i) + "," + Math.toDegrees(br.get(FlightDataType.TYPE_AOA).get(i)) + "," + cl.get(i) + "," + br.get(FlightDataType.TYPE_CG_LOCATION).get(i));
    }
    new GeneralRocketSaver().save(new File(a[1]), doc);
    if (a.length > 3) renderImages(rocket, sim, a[3]);
    System.out.println("saved " + a[1]);
  }

  // OpenRocket's OWN renderers (same code as the GUI): design figure and simulation plots, drawn headless to PNG
  static void renderImages(Rocket rocket, Simulation sim, String dir) {
    new File(dir).mkdirs();
    try {
      RocketFigure fig = new RocketFigure(rocket);
      fig.setType(RocketPanel.VIEW_TYPE.SideView);
      int w = 1800, h = 420; fig.setSize(w, h); fig.setBackground(Color.WHITE);
      BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
      Graphics2D g = img.createGraphics(); g.setColor(Color.WHITE); g.fillRect(0, 0, w, h);
      fig.doLayout(); fig.paint(g); g.dispose(); ImageIO.write(img, "png", new File(dir + "/openrocket_design_side.png"));
      System.out.println("IMAGE openrocket_design_side.png");
    } catch (Throwable t) { System.out.println("IMAGE_FAIL design " + t); t.printStackTrace(System.out); }
    try {
      Constructor<SimulationPlot> c = SimulationPlot.class.getDeclaredConstructor(Simulation.class, PlotConfiguration.class, boolean.class);
      c.setAccessible(true);
      String[] names = {"vertical", "stability", "total"};
      for (int i = 0; i < Math.min(3, PlotConfiguration.DEFAULT_CONFIGURATIONS.length); i++) {
        PlotConfiguration cfg = PlotConfiguration.DEFAULT_CONFIGURATIONS[i];
        SimulationPlot sp = c.newInstance(sim, cfg, true);
        Method m = SimulationPlot.class.getDeclaredMethod("getJFreeChart"); m.setAccessible(true);
        org.jfree.chart.JFreeChart chart = (org.jfree.chart.JFreeChart) m.invoke(sp);
        org.jfree.chart.ChartUtilities.saveChartAsPNG(new File(dir + "/openrocket_plot_" + names[i] + ".png"), chart, 1400, 700);
        System.out.println("IMAGE openrocket_plot_" + names[i] + ".png  (" + cfg.getName() + ")");
      }
    } catch (Throwable t) { System.out.println("IMAGE_FAIL plot " + t); t.printStackTrace(System.out); }
  }
}
