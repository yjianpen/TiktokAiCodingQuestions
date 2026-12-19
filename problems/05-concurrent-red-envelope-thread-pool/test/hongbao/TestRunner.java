package hongbao;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Future;

/**
 * Minimal test harness (no JUnit, so it runs offline):
 *   ./build.sh test
 * Add a test by writing a static void method and listing it in TESTS.
 */
public final class TestRunner {
    interface Test { void run() throws Exception; }

    private static final Instant T0 = Instant.parse("2027-02-06T00:00:00Z");  // Spring Festival eve
    private static final Instant LATER = T0.plusSeconds(24 * 3600);

    private static final Map<String, Test> TESTS = new java.util.LinkedHashMap<>();
    static {
        TESTS.put("money renders fen as yuan", TestRunner::moneyRendersYuan);
        TESTS.put("shares add up to the total", TestRunner::sharesAddUpToTotal);
        TESTS.put("last share takes the rest", TestRunner::lastShareTakesTheRest);
        TESTS.put("grab pays the user", TestRunner::grabPaysTheUser);
        TESTS.put("second tap by the same user is refused", TestRunner::secondTapRefused);
        TESTS.put("envelope sells out", TestRunner::envelopeSellsOut);
        TESTS.put("unknown envelope", TestRunner::unknownEnvelope);
        TESTS.put("expired envelope refunds the rest once", TestRunner::expiredEnvelopeRefundsOnce);
        TESTS.put("grab through the server", TestRunner::grabThroughServer);
        TESTS.put("concurrent grabs never oversell", TestRunner::concurrentGrabsNeverOversell);
        TESTS.put("concurrent credits all land", TestRunner::concurrentCreditsAllLand);
        TESTS.put("tiny and ordinary envelopes split exactly", TestRunner::tinyAndOrdinaryEnvelopesSplitExactly);
        TESTS.put("a full server answers BUSY at once", TestRunner::fullServerAnswersBusyAtOnce);
        TESTS.put("workers have names", TestRunner::workersHaveNames);
        TESTS.put("close finishes accepted taps, within a limit", TestRunner::closeFinishesAcceptedTapsWithinALimit);
        TESTS.put("a refund and grabs of the same envelope pay each fen once", TestRunner::refundAndGrabsPayEachFenOnce);
    }

    public static void main(String[] args) {
        int failed = 0;
        for (Map.Entry<String, Test> t : TESTS.entrySet()) {
            try {
                t.getValue().run();
                System.out.println("PASS  " + t.getKey());
            } catch (Throwable e) {
                failed++;
                System.out.println("FAIL  " + t.getKey() + ": " + e);
            }
        }
        System.out.println((TESTS.size() - failed) + "/" + TESTS.size() + " passed");
        System.exit(failed == 0 ? 0 : 1);
    }

    // ---- helpers -------------------------------------------------------

    static void check(boolean cond, String msg) {
        if (!cond) throw new AssertionError(msg);
    }

    static void eq(Object want, Object got) {
        if (!java.util.Objects.equals(want, got)) throw new AssertionError("want <" + want + "> got <" + got + ">");
    }

    static EnvelopeService service(Ledger ledger) {
        return new EnvelopeService(ledger, new Splitter(7), new RiskCheck(0));
    }

    // ---- tests -----------------------------------------------------------

    static void moneyRendersYuan() {
        eq("CNY 1,234.56", Money.yuan(123456));
        eq("CNY 0.05", Money.yuan(5));
        eq("-CNY 0.05", Money.yuan(-5));
    }

    static void sharesAddUpToTotal() {
        Splitter splitter = new Splitter(1);
        long remaining = 10_000;  // CNY 100.00 for 10 people
        long sum = 0;
        for (int left = 10; left >= 1; left--) {
            long share = splitter.nextShare(remaining, left);
            check(share > 0, "share " + share + " is not positive");
            sum += share;
            remaining -= share;
        }
        eq(10_000L, sum);
    }

    static void lastShareTakesTheRest() {
        eq(1234L, new Splitter(1).nextShare(1234, 1));
    }

    static void grabPaysTheUser() {
        Ledger ledger = new Ledger();
        EnvelopeService svc = service(ledger);
        String id = svc.create("boss", 1000, 3, LATER);
        GrabResult r = svc.grab(id, "alice");
        eq(GrabResult.Status.OK, r.status());
        eq(r.fen(), ledger.balance("alice"));
        eq(2, svc.get(id).remainingCount());
        eq(1000 - r.fen(), svc.get(id).remainingFen());
    }

    static void secondTapRefused() {
        Ledger ledger = new Ledger();
        EnvelopeService svc = service(ledger);
        String id = svc.create("boss", 1000, 3, LATER);
        long first = svc.grab(id, "alice").fen();
        eq(GrabResult.Status.ALREADY_GRABBED, svc.grab(id, "alice").status());
        eq(first, ledger.balance("alice"));
    }

    static void envelopeSellsOut() {
        Ledger ledger = new Ledger();
        EnvelopeService svc = service(ledger);
        String id = svc.create("boss", 888, 2, LATER);
        eq(GrabResult.Status.OK, svc.grab(id, "alice").status());
        eq(GrabResult.Status.OK, svc.grab(id, "bob").status());
        eq(GrabResult.Status.SOLD_OUT, svc.grab(id, "carol").status());
        eq(888L, ledger.total());
    }

    static void unknownEnvelope() {
        eq(GrabResult.Status.NOT_FOUND, service(new Ledger()).grab("E404", "alice").status());
    }

    static void expiredEnvelopeRefundsOnce() {
        Ledger ledger = new Ledger();
        EnvelopeService svc = service(ledger);
        String id = svc.create("boss", 1000, 3, T0.plusSeconds(60));
        long alice = svc.grab(id, "alice").fen();
        eq(0L, svc.refundExpired(T0.plusSeconds(59)));
        eq(1000 - alice, svc.refundExpired(T0.plusSeconds(60)));
        eq(0L, svc.refundExpired(T0.plusSeconds(61)));
        eq(1000 - alice, ledger.balance("boss"));
        eq(GrabResult.Status.EXPIRED, svc.grab(id, "bob").status());
        eq(1000L, ledger.total());
    }

    static void grabThroughServer() throws Exception {
        Ledger ledger = new Ledger();
        EnvelopeService svc = service(ledger);
        String id = svc.create("boss", 500, 1, LATER);
        try (GrabServer server = new GrabServer(svc, 2)) {
            GrabResult r = server.submit(id, "alice").get();
            eq(GrabResult.ok(500), r);
        }
        eq(500L, ledger.balance("alice"));
    }

    static void concurrentGrabsNeverOversell() throws Exception {
        // 200 envelopes of 3 shares; 20 users double-tap every envelope, on 16 threads.
        // No risk-check latency, so the threads collide on the same envelope constantly.
        EnvelopeService svc = new EnvelopeService(new Ledger(), new Splitter(7), new RiskCheck(0));
        List<String> ids = new ArrayList<>();
        List<Future<GrabResult>> taps = new ArrayList<>();
        try (GrabServer server = new GrabServer(svc, 16)) {
            for (int e = 0; e < 200; e++) {
                String id = svc.create("boss", 300, 3, LATER);
                ids.add(id);
                for (int i = 0; i < 40; i++) {
                    taps.add(server.submit(id, "user-" + i / 2));  // a double tap: two requests in a row
                }
            }
            for (Future<GrabResult> tap : taps) {
                tap.get();
            }
        }
        for (String id : ids) {
            RedEnvelope env = svc.get(id);
            eq(0, env.remainingCount());
            eq(0L, env.remainingFen());
            eq(3, env.grabbedBy.size());  // three different users, one share each
        }
    }

    static void concurrentCreditsAllLand() throws Exception {
        // alice grabs one share of each of 5,000 envelopes at once: 5,000 credits to one balance.
        Ledger ledger = new Ledger();
        EnvelopeService svc = new EnvelopeService(ledger, new Splitter(7), new RiskCheck(0));
        List<Future<GrabResult>> taps = new ArrayList<>();
        long paid = 0;
        try (GrabServer server = new GrabServer(svc, 16)) {
            for (int e = 0; e < 5000; e++) {
                taps.add(server.submit(svc.create("boss", 500, 5, LATER), "alice"));
            }
            for (Future<GrabResult> tap : taps) {
                paid += tap.get().fen();
            }
        }
        eq(paid, ledger.balance("alice"));
        eq(paid, ledger.total());
    }

    static void tinyAndOrdinaryEnvelopesSplitExactly() {
        int aboveMean = 0;
        for (int seed = 0; seed < 400; seed++) {
            Splitter splitter = new Splitter(seed);
            int count = 2 + seed % 19;  // 2 to 20 people
            long total = seed % 2 == 0 ? count + seed % 4 : 100 + seed * 97L;  // a few fen, or ordinary
            long remaining = total;
            for (int left = count; left >= 1; left--) {
                long share = splitter.nextShare(remaining, left);
                String what = "seed " + seed + ", " + left + " of " + count + " left, share " + share + " of " + remaining;
                check(share >= 1, what + ": below 1 fen");
                check(left == 1 || share <= remaining * 2 / left, what + ": above twice the mean");
                check(remaining - share >= left - 1, what + ": less than 1 fen left for each person to come");
                if (left > 1 && share > remaining / left) {
                    aboveMean++;
                }
                remaining -= share;
            }
            eq(0L, remaining);  // the shares add up to the total
        }
        check(aboveMean > 1000, "only " + aboveMean + " shares above the mean: not the double-the-mean rule");
    }

    static void fullServerAnswersBusyAtOnce() throws Exception {
        // 1 worker, stuck for 300 ms in the risk check, so its queue of 500 fills up.
        EnvelopeService svc = new EnvelopeService(new Ledger(), new Splitter(7), new RiskCheck(300_000_000));
        String id = svc.create("boss", 500, 1, LATER);
        int busy = 0;
        try (GrabServer server = new GrabServer(svc, 1)) {
            Future<GrabResult> first = server.submit(id, "alice");
            long start = System.nanoTime();
            for (int i = 0; i < 600; i++) {
                // A missing envelope fails before the risk check, so the queued taps finish fast later.
                Future<GrabResult> tap = server.submit("missing", "user-" + i);
                if (tap.isDone() && tap.get().status() == GrabResult.Status.BUSY) {
                    busy++;
                }
            }
            long tookMs = (System.nanoTime() - start) / 1_000_000;
            check(tookMs < 200, "600 submits took " + tookMs + " ms: the caller was made to wait");
            eq(GrabServer.QUEUE_PER_THREAD, server.queueDepth());  // full, and no fuller
            eq(GrabResult.ok(500), first.get());
        }
        eq(600 - GrabServer.QUEUE_PER_THREAD, busy);
    }

    static void workersHaveNames() throws Exception {
        // While a tap is stuck in the risk check, find the thread running it in a thread dump.
        EnvelopeService svc = new EnvelopeService(new Ledger(), new Splitter(7), new RiskCheck(200_000_000));
        try (GrabServer server = new GrabServer(svc, 2)) {
            Future<GrabResult> tap = server.submit(svc.create("boss", 500, 1, LATER), "alice");
            Thread.sleep(50);
            List<String> inRiskCheck = new ArrayList<>();
            for (Map.Entry<Thread, StackTraceElement[]> thread : Thread.getAllStackTraces().entrySet()) {
                for (StackTraceElement frame : thread.getValue()) {
                    if (frame.getClassName().equals("hongbao.RiskCheck")) {
                        inRiskCheck.add(thread.getKey().getName());
                    }
                }
            }
            eq(List.of(GrabServer.WORKER_NAME + "1"), inRiskCheck);
            eq(GrabResult.ok(500), tap.get());
        }
    }

    static void closeFinishesAcceptedTapsWithinALimit() throws Exception {
        // 1 worker, 5 taps of 50 ms each, closed at once: all 5 were accepted, so all 5 finish.
        EnvelopeService quick = new EnvelopeService(new Ledger(), new Splitter(7), new RiskCheck(50_000_000));
        String id = quick.create("boss", 500, 5, LATER);
        List<Future<GrabResult>> taps = new ArrayList<>();
        GrabServer server = new GrabServer(quick, 1);
        for (int i = 0; i < 5; i++) {
            taps.add(server.submit(id, "user-" + i));
        }
        server.close();
        for (Future<GrabResult> tap : taps) {
            check(tap.isDone(), "close() returned before an accepted tap finished");
            eq(GrabResult.Status.OK, tap.get().status());
        }
        eq(GrabResult.Status.BUSY, server.submit(id, "late").get().status());

        // A tap stuck for 10 s: close() gives up after its limit, and the tap queued behind it
        // is cancelled rather than left for its caller to wait on forever.
        EnvelopeService stuck = new EnvelopeService(new Ledger(), new Splitter(7), new RiskCheck(10_000_000_000L));
        String slow = stuck.create("boss", 500, 5, LATER);
        GrabServer stuckServer = new GrabServer(stuck, 1);
        stuckServer.submit(slow, "alice");
        Future<GrabResult> queued = stuckServer.submit(slow, "bob");
        long start = System.nanoTime();
        stuckServer.close();
        long tookMs = (System.nanoTime() - start) / 1_000_000;
        check(tookMs >= GrabServer.CLOSE_LIMIT_MS && tookMs < GrabServer.CLOSE_LIMIT_MS + 500,
                "close() took " + tookMs + " ms, not its " + GrabServer.CLOSE_LIMIT_MS + " ms limit");
        check(queued.isCancelled(), "a queued tap was neither run nor cancelled");
    }

    static void refundAndGrabsPayEachFenOnce() throws Exception {
        // 1,000 envelopes of 8 shares, 8 grabbers each, on 16 threads. Envelope e expires once
        // about 8e + 4 taps are handled, so the sweep below refunds it while it is being grabbed.
        Ledger ledger = new Ledger();
        EnvelopeService svc = new EnvelopeService(ledger, new Splitter(7), new RiskCheck(20_000));
        List<String> ids = new ArrayList<>();
        List<Future<GrabResult>> taps = new ArrayList<>();
        try (GrabServer server = new GrabServer(svc, 16)) {
            for (int e = 0; e < 1000; e++) {
                ids.add(svc.create("sender-" + e, 800 + e, 8, T0.plusMillis(8L * e + 4)));
            }
            for (int e = 0; e < 1000; e++) {
                for (int u = 0; u < 8; u++) {
                    taps.add(server.submit(ids.get(e), "user-" + u));
                }
            }
            while (svc.grabsHandled() < taps.size()) {
                svc.refundExpired(T0.plusMillis(svc.grabsHandled()));
            }
        }
        svc.refundExpired(LATER);
        long[] paid = new long[ids.size()];
        for (int i = 0; i < taps.size(); i++) {
            paid[i / 8] += taps.get(i).get().fen();
        }
        int wrong = 0;
        for (int e = 0; e < ids.size(); e++) {
            if (paid[e] + ledger.balance("sender-" + e) != 800 + e) {
                wrong++;
            }
        }
        eq(0, wrong);  // envelopes where grabbers plus the sender got more or less than the total
    }
}
