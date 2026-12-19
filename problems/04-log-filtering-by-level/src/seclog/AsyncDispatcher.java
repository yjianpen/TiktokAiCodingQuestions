package seclog;

import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Moves events off the calling thread. Producers enqueue; a single worker
 * thread delivers to appenders, so appenders see events one at a time.
 *
 * The queue is bounded: under overload we drop rather than block the
 * request threads that are logging, except for audit events (see submit).
 */
final class AsyncDispatcher {
    private record Envelope(LogEvent event, List<Appender> targets) {}

    private final BlockingQueue<Envelope> queue;
    private final Thread worker;
    private volatile boolean running = true;
    private final AtomicLong dropped = new AtomicLong();
    private final AtomicLong delivered = new AtomicLong();
    private final AtomicLong appenderErrors = new AtomicLong();

    AsyncDispatcher(int capacity) {
        this.queue = new ArrayBlockingQueue<>(capacity);
        this.worker = new Thread(this::loop, "seclog-dispatcher");
        this.worker.setDaemon(true);
        this.worker.start();
    }

    /**
     * Queues an event. A full queue drops it, except an audit event (tagged security): its
     * producer waits for room instead, for as long as the dispatcher runs. The worker itself
     * never waits, since it is the only thread that makes room.
     */
    boolean submit(LogEvent event, List<Appender> targets) {
        Envelope env = new Envelope(event, targets);
        boolean wait = event.hasTag(LogManager.AUDIT_TAG) && Thread.currentThread() != worker;
        try {
            if (running && queue.offer(env)) {
                return true;
            }
            while (wait && running) {  // re-check running, so shutdown never strands a waiting producer
                if (queue.offer(env, 50, TimeUnit.MILLISECONDS)) {
                    return true;
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        dropped.incrementAndGet();
        return false;
    }

    private void loop() {
        while (running) {
            try {
                Envelope env = queue.poll(50, TimeUnit.MILLISECONDS);
                if (env != null) {
                    deliver(env);
                }
            } catch (InterruptedException e) {
                return;
            }
        }
    }

    private void deliver(Envelope env) {
        for (Appender a : env.targets()) {
            try {
                a.append(env.event());
            } catch (RuntimeException ex) {
                appenderErrors.incrementAndGet();
            }
        }
        delivered.incrementAndGet();
    }

    /** How long close() may spend finishing the worker's event and delivering the backlog. */
    static final long DRAIN_LIMIT_MS = 2000;

    /**
     * Stops the worker, then delivers what is still queued on the closing thread. Called once
     * from LogManager.close(). Every queued event ends up delivered or counted as dropped.
     *
     * The worker is not interrupted: it finishes the event it holds and exits within one poll.
     * If it is still stuck in a slow appender at the limit, nothing more is delivered (so two
     * threads never call appenders at once) and the backlog is counted as dropped. Events are
     * also dropped if the limit runs out mid-backlog. They are counted with queue-full drops.
     */
    void shutdown() {
        running = false;
        long deadline = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(DRAIN_LIMIT_MS);
        try {
            worker.join(DRAIN_LIMIT_MS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        Envelope env;
        while ((env = queue.poll()) != null) {
            if (worker.isAlive() || System.nanoTime() > deadline) {
                dropped.incrementAndGet();
            } else {
                deliver(env);
            }
        }
    }

    long dropped() { return dropped.get(); }
    long delivered() { return delivered.get(); }
    long appenderErrors() { return appenderErrors.get(); }
    int queued() { return queue.size(); }
}
