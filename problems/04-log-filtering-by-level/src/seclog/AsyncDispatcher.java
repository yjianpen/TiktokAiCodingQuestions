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
 * request threads that are logging.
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

    boolean submit(LogEvent event, List<Appender> targets) {
        if (!running) {
            dropped.incrementAndGet();
            return false;
        }
        if (!queue.offer(new Envelope(event, targets))) {
            dropped.incrementAndGet();
            return false;
        }
        return true;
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

    /** Stops the worker. Called once from LogManager.close(). */
    void shutdown() {
        running = false;
        worker.interrupt();
        try {
            worker.join(1000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    long dropped() { return dropped.get(); }
    long delivered() { return delivered.get(); }
    long appenderErrors() { return appenderErrors.get(); }
    int queued() { return queue.size(); }
}
