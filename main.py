import gc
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


def _read_raw_file(in_path: str) -> bytes:
    fd = _os.open(in_path, _RFLAGS)
    sz = _os.fstat(fd).st_size
    data = _os.read(fd, sz)
    if len(data) < sz:
        parts = [data]
        rem = sz - len(data)
        while rem > 0:
            chunk = _os.read(fd, rem)
            if not chunk:
                break
            parts.append(chunk)
            rem -= len(chunk)
        data = b"".join(parts)
    _os.close(fd)
    return data


def _lis_bytes_fixed(it) -> int:
    bl = bisect_left
    first = next(it)
    for x in it:
        if x > first:
            tails = [first, x]
            break
        first = x
    else:
        return 1
    app = tails.append
    while True:
        try:
            for x in it:
                tails[bl(tails, x)] = x
            return len(tails)
        except IndexError:
            app(x)
            last = x
            end = len(tails) - 1
            misses = 0
            for x in it:
                if x > last:
                    app(x)
                    last = x
                    end += 1
                    misses = 0
                else:
                    i = bl(tails, x)
                    tails[i] = x
                    if i == end:
                        last = x
                    misses += 1
                    if misses == 20:
                        break
            else:
                return end + 1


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

        d1, rem = divmod(le - sp, n)
        if rem == 0 and d1 > 1 and raw[sp + d1] == 32 and raw.count(32, sp, le) == n:
            b0 = raw[sp + 1]
            if b0 != 45 and raw.find(45, sp + 1, le) == -1:
                if raw[sp + d1 : le : d1] == b" " * (n - 1):
                    out[idx] = str(_lis_bytes_fixed(iter(raw[sp + 1 : le].split())))
                    continue
            elif b0 == 45 and raw.count(45, sp + 1, le) == n:
                if raw[sp + d1 : le : d1] == b" " * (n - 1):
                    out[idx] = str(_lis_bytes_fixed(reversed(raw[sp + 1 : le].split())))
                    continue

        p = sp + 1
        tails = None
        rising = False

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
            while True:
                if not rising:
                    grows = 0
                    while grows < 6:
                        try:
                            for x in it:
                                tails[bl(tails, x)] = x
                            break
                        except IndexError:
                            app(x)
                            grows += 1
                    else:
                        rising = True
                        continue
                    break
                else:
                    last = tails[-1]
                    end = len(tails) - 1
                    misses = 0
                    for x in it:
                        if x > last:
                            app(x)
                            last = x
                            end += 1
                            misses = 0
                        else:
                            i = bl(tails, x)
                            tails[i] = x
                            if i == end:
                                last = x
                            misses += 1
                            if misses == 20:
                                rising = False
                                break
                    else:
                        break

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
    _os.close(fd)


def main() -> None:
    gc.disable()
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
