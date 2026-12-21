from _bisect import bisect_left

try:
    import posix as _os
except ImportError:
    import nt as _os


def _get_env_dir(k_str: str, k_bytes: bytes, fallback: str) -> str:
    env = _os.environ
    val = env.get(k_str) if k_str in env else env.get(k_bytes)
    if not val:
        return fallback
    return val.decode() if isinstance(val, bytes) else val


_RFLAGS = _os.O_RDONLY | getattr(_os, "O_BINARY", 0)
_READ_CAP = 1 << 25


def _read_raw_file(in_path: str) -> bytes:
    fd = _os.open(in_path, _RFLAGS)
    data = _os.read(fd, _READ_CAP)
    if len(data) == _READ_CAP:
        parts = [data]
        while True:
            chunk = _os.read(fd, _READ_CAP)
            if not chunk:
                break
            parts.append(chunk)
        data = b"".join(parts)
    return data


def _solve_lis_lines(raw: bytes) -> bytes:
    bl = bisect_left
    raw_len = len(raw)
    if raw_len == 0:
        return b""
    nl = raw.find(10)
    if nl == -1:
        return b""
    k = int(raw[:nl])
    out = [None] * k
    chunk_sz = 32768
    pos = nl + 1

    for idx in range(k):
        le = raw.find(10, pos)
        if le == -1:
            le = raw_len
        sp = raw.find(32, pos, le)
        n = int(raw[pos:sp])
        pos = le + 1
        if n <= 2:
            if n <= 1:
                out[idx] = "1" if n == 1 else "0"
            else:
                sp2 = raw.find(32, sp + 1, le)
                out[idx] = "2" if int(raw[sp + 1 : sp2]) < int(raw[sp2 + 1 : le]) else "1"
            continue

        p = sp + 1
        tails = None

        while p < le:
            if le - p <= chunk_sz:
                q = le
            else:
                q = raw.rfind(32, p, p + chunk_sz)
                if q <= p:
                    q = raw.find(32, p + chunk_sz, le)
                    if q == -1:
                        q = le

            it = map(int, raw[p:q].split())
            p = q + 1

            if tails is None:
                try:
                    first = next(it)
                except StopIteration:
                    continue
                for x in it:
                    if x > first:
                        tails = [first, x]
                        break
                    first = x
                if tails is None:
                    tails = [first]
                    continue

            if len(tails) == 1:
                first = tails[0]
                for x in it:
                    if x > first:
                        tails.append(x)
                        break
                    first = x
                if len(tails) == 1:
                    tails[0] = first
                    continue

            app = tails.append
            grows = 0
            while grows < 48:
                try:
                    for x in it:
                        tails[bl(tails, x)] = x
                    break
                except IndexError:
                    app(x)
                    grows += 1
            else:
                first = tails[0]
                last = tails[-1]
                prev_last = tails[-2]
                for x in it:
                    if x > last:
                        app(x)
                        prev_last = last
                        last = x
                    elif x > prev_last:
                        tails[-1] = x
                        last = x
                    elif x <= first:
                        first = x
                        tails[0] = x
                    else:
                        tails[bl(tails, x)] = x
                        prev_last = tails[-2]

        out[idx] = str(len(tails))

    return ("\n".join(out) + "\n").encode("ascii")


_WFLAGS = _os.O_WRONLY | _os.O_CREAT | _os.O_TRUNC | getattr(_os, "O_BINARY", 0)


def _write_all_fd(out_dir: str, out_path: str, payload: bytes) -> None:
    try:
        fd = _os.open(out_path, _WFLAGS, 0o644)
    except FileNotFoundError:
        _os.mkdir(out_dir)
        fd = _os.open(out_path, _WFLAGS, 0o644)
    n = len(payload)
    sent = _os.write(fd, payload)
    if sent < n:
        mv = memoryview(payload)
        while sent < n:
            sent += _os.write(fd, mv[sent:])


def main() -> None:
    in_dir = _get_env_dir("MAKEFUN_INPUT_DIR", b"MAKEFUN_INPUT_DIR", "/input")
    out_dir = _get_env_dir("MAKEFUN_OUTPUT_DIR", b"MAKEFUN_OUTPUT_DIR", "/output")

    in_path = ""
    out_path = ""
    for entry in _os.listdir(in_dir):
        fname = entry.decode() if isinstance(entry, bytes) else entry
        if fname.endswith(".in"):
            in_path = f"{in_dir}/{fname}"
            out_path = f"{out_dir}/{fname[:-3]}.out"
            break
    if not in_path:
        return

    raw = _read_raw_file(in_path)
    payload = _solve_lis_lines(raw)
    _write_all_fd(out_dir, out_path, payload)
    _os._exit(0)


if __name__ == "__main__":
    main()
