package seclog;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * Runs the security services' event generators through the logging pipeline
 * and prints a reconciliation summary.
 *
 * <pre>
 *   java -cp out seclog.Main [--events N] [--levels SPEC] [--console] [--console-level LEVEL] [--sources auth,waf,edr,dns]
 * </pre>
 */
public final class Main {
    public static void main(String[] args) throws Exception {
        int events = 5000;
        String levels = "root=INFO";
        boolean console = false;
        Level consoleLevel = null;  // none: the console gets whatever passes the loggers
        String sources = "auth,waf,edr,dns";
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--events" -> events = Integer.parseInt(args[++i]);
                case "--levels" -> levels = args[++i];
                case "--console" -> console = true;
                case "--console-level" -> {  // implies --console
                    console = true;
                    consoleLevel = Level.parse(args[++i]);
                }
                case "--sources" -> sources = args[++i];
                default -> {
                    System.err.println("unknown argument: " + args[i]);
                    System.exit(2);
                }
            }
        }

        LogManager manager = new LogManager();
        manager.configure(levels);
        CountingAppender counter = new CountingAppender();
        manager.root().addAppender(counter);
        if (console) {
            manager.root().addAppender(new ConsoleAppender("console"));
            manager.setAppenderLevel("console", consoleLevel);
        }

        List<String> names = List.of(sources.split(","));
        ExecutorService pool = Executors.newFixedThreadPool(names.size());
        List<EventGenerator> gens = new ArrayList<>();
        long seed = 42;
        for (String s : names) {
            gens.add(new EventGenerator(s.trim(), events, seed++, manager));
        }
        gens.forEach(pool::submit);
        pool.shutdown();
        if (!pool.awaitTermination(60, TimeUnit.SECONDS)) {
            System.err.println("generators did not finish");
        }
        manager.close();

        printSummary(manager, counter);
    }

    static void printSummary(LogManager manager, CountingAppender counter) {
        Map<String, Long> produced = EventGenerator.producedSnapshot();
        Map<String, Long> delivered = counter.bySource();
        Map<String, Long> filtered = manager.filteredBySource();
        System.out.println("source   produced  filtered  delivered  unaccounted  audit  audit lost");
        long totalMissing = 0;
        long totalAuditLost = 0;
        for (String s : produced.keySet()) {
            long p = produced.get(s);
            long f = filtered.getOrDefault(s, 0L);
            long d = delivered.getOrDefault(s, 0L);
            long missing = p - f - d;
            totalMissing += missing;
            long audit = EventGenerator.PRODUCED_AUDIT.getOrDefault(s, 0L);  // Problem 4: must all arrive
            long auditLost = audit - counter.auditBySource.getOrDefault(s, 0L);
            totalAuditLost += auditLost;
            System.out.printf("%-8s %8d  %8d  %9d  %11d  %5d  %10d%n", s, p, f, d, missing, audit, auditLost);
        }
        System.out.println("by level: " + counter.byLevel());
        System.out.println("pipeline: " + manager.stats());
        System.out.println("unaccounted total: " + totalMissing);
        System.out.println("audit lost total: " + totalAuditLost);
    }
}
