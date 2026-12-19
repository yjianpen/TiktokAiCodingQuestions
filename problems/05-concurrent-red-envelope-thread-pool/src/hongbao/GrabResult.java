package hongbao;

/** What one tap on an envelope got the user. */
public record GrabResult(Status status, long fen) {
    public enum Status { OK, ALREADY_GRABBED, SOLD_OUT, EXPIRED, NOT_FOUND, BUSY }

    static GrabResult ok(long fen) { return new GrabResult(Status.OK, fen); }

    static GrabResult of(Status status) { return new GrabResult(status, 0); }
}
