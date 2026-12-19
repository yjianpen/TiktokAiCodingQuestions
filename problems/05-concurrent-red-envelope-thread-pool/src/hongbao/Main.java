package hongbao;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * Simulates the Spring Festival rush: senders create envelopes, users tap them (each tap is
 * a request), a sweeper refunds expired envelopes, then everything is reconciled.
 *
 * <p>Time is simulated so that runs behave the same on any machine: one day passes over the
 * rush, in step with the requests the service has handled, and envelopes expire
 * {@code --expiry} percent of the way through it. The sweeper checks every 5 ms of real time.
 *
 * <pre>
 *   java -cp out hongbao.Main [--envelopes N] [--users N] [--threads N] [--taps N] [--expiry PCT] [--seed N]
 * </pre>
 */
public final class Main {
    record Tap(String envelopeId, String userId) {}

    private static final Instant START = Instant.parse("2027-02-06T00:00:00Z");  // Spring Festival eve
    private static final Duration DAY = Duration.ofDays(1);

    public static void main(String[] args) throws Exception {
        int envelopes = 1000;
        int users = 5000;
        int threads = 16;
        int taps = 2;          // users double-tap: each grabber sends this many requests
        int expiryPercent = 80;
        long seed = 42;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--envelopes" -> envelopes = Integer.parseInt(args[++i]);
                case "--users" -> users = Integer.parseInt(args[++i]);
                case "--threads" -> threads = Integer.parseInt(args[++i]);
                case "--taps" -> taps = Integer.parseInt(args[++i]);
                case "--expiry" -> expiryPercent = Integer.parseInt(args[++i]);
                case "--seed" -> seed = Long.parseLong(args[++i]);
                default -> {
                    System.err.println("unknown argument: " + args[i]);
                    System.exit(2);
                }
            }
        }
        System.out.printf("hongbao: %,d envelopes, %,d users, %d threads, %d taps per grabber, expiry at %d%%, seed %d%n",
                envelopes, users, threads, taps, expiryPercent, seed);

        Ledger ledger = new Ledger();
        EnvelopeService service = new EnvelopeService(ledger, new Splitter(seed), new RiskCheck(200_000));
        Random random = new Random(seed);

        // Senders create envelopes: a few are tiny (a few jiao split many ways), most are CNY 1-200.
        long createdFen = 0;
        int createdShares = 0;
        Map<String, Integer> sharesOf = new HashMap<>();
        List<Tap> requests = new ArrayList<>();
        Instant expiresAt = START.plus(DAY.multipliedBy(expiryPercent).dividedBy(100));
        for (int e = 0; e < envelopes; e++) {
            int count = 1 + random.nextInt(20);
            long totalFen = random.nextInt(10) == 0 ? count + random.nextInt(3 * count) : 100 + random.nextInt(20_000);
            String id = service.create("sender-" + e, totalFen, count, expiresAt);
            createdFen += totalFen;
            createdShares += count;
            sharesOf.put(id, count);
            int grabbers = 5 + random.nextInt(26);  // group size: sometimes fewer people than shares
            for (int g = 0; g < grabbers; g++) {
                String user = "user-" + random.nextInt(users);
                for (int t = 0; t < taps; t++) {
                    requests.add(new Tap(id, user));
                }
            }
        }
        Collections.shuffle(requests, random);

        ScheduledExecutorService sweeper = Executors.newSingleThreadScheduledExecutor();
        int total = requests.size();
        sweeper.scheduleAtFixedRate(
                () -> service.refundExpired(START.plus(DAY.multipliedBy(service.grabsHandled()).dividedBy(total))),
                5, 5, TimeUnit.MILLISECONDS);

        try {
            run(service, ledger, requests, threads, createdFen, sharesOf);
        } finally {
            sweeper.shutdown();
        }
    }

    private static void run(EnvelopeService service, Ledger ledger, List<Tap> requests, int threads,
                            long createdFen, Map<String, Integer> sharesOf) throws Exception {
        Map<GrabResult.Status, Integer> byStatus = new EnumMap<>(GrabResult.Status.class);
        Map<Tap, Integer> okPerGrabber = new HashMap<>();
        Map<String, Integer> okPerEnvelope = new HashMap<>();
        long paidFen = 0;
        int badShares = 0;
        int peakQueue = 0;
        int busy = 0;
        try (GrabServer server = new GrabServer(service, threads)) {
            List<Future<GrabResult>> futures = new ArrayList<>(requests.size());
            for (Tap tap : requests) {
                Future<GrabResult> f = server.submit(tap.envelopeId(), tap.userId());
                while (f.isDone() && f.get().status() == GrabResult.Status.BUSY) {
                    busy++;  // like the app: back off, then tap again
                    Thread.sleep(1);
                    f = server.submit(tap.envelopeId(), tap.userId());
                }
                futures.add(f);
                peakQueue = Math.max(peakQueue, server.queueDepth());
            }
            for (int i = 0; i < futures.size(); i++) {
                GrabResult r = futures.get(i).get();
                byStatus.merge(r.status(), 1, Integer::sum);
                if (r.status() == GrabResult.Status.OK) {
                    paidFen += r.fen();
                    okPerGrabber.merge(requests.get(i), 1, Integer::sum);
                    okPerEnvelope.merge(requests.get(i).envelopeId(), 1, Integer::sum);
                    if (r.fen() <= 0) {
                        badShares++;
                    }
                }
            }
        }
        Thread.sleep(50);  // the day is over: let the sweeper refund what is left

        int createdShares = sharesOf.values().stream().mapToInt(Integer::intValue).sum();
        int paidShares = byStatus.getOrDefault(GrabResult.Status.OK, 0);
        long oversold = okPerEnvelope.entrySet().stream().filter(e -> e.getValue() > sharesOf.get(e.getKey())).count();
        long doubleGrabs = okPerGrabber.values().stream().filter(n -> n > 1).count();
        long refundedFen = service.refundedFen();
        System.out.printf("requests      %,d, peak queue depth %,d, answered BUSY and retried %,d%n",
                requests.size(), peakQueue, busy);
        System.out.println("results       " + byStatus);
        System.out.printf("shares        created %,d, paid %,d%n", createdShares, paidShares);
        System.out.printf("oversold      %d envelopes paid out more shares than they hold%n", oversold);
        System.out.printf("double grabs  %d users got more than one share of the same envelope%n", doubleGrabs);
        System.out.printf("bad shares    %d paid shares of CNY 0.00 or less%n", badShares);
        System.out.printf("money         created %s, paid %s, refunded %s, unaccounted %s%n",
                Money.yuan(createdFen), Money.yuan(paidFen), Money.yuan(refundedFen),
                Money.yuan(createdFen - paidFen - refundedFen));
        System.out.printf("ledger        balances %s, paid + refunded %s, drift %s%n",
                Money.yuan(ledger.total()), Money.yuan(paidFen + refundedFen),
                Money.yuan(ledger.total() - paidFen - refundedFen));
    }
}
