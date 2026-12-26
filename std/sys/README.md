# System services (`std/sys`)

`std/sys/` holds the standard library's granular capability services (`Fs`, `Net`, `Poll`, `Signals`, `Env`, and others), together with their machine layers, platform PALs, and focused test layers. It is a plain subfolder of `std` with no nested `package.luce`. The `Process` service itself is declared in sibling `../sys.luce`, while `process.luce` provides `SystemProcess` and `Process.Test`. Production (non-test) `.luce` files keep flat `namespace` headers (`std`, `std.sys`, or `std.rt`), though `dns.luce`, `shared_rw_map.luce`, and `uring.luce` switch between them mid-file; `*_tests.luce` files may use dedicated test namespaces. `Host` is not a separate service: it is a composite layer bundle in `host.luce`.

## Subfolders

| Folder | Role |
| --- | --- |
| `fs/` | Host filesystem helpers (`os.luce`, `stat.luce`, `tree.luce`), exposed through the `fs.luce` facade |
| `host/` | Host directory helpers, exposed through the `host.luce` facade |
| `pal/watch/` | Recursive filesystem-watch backends: `darwin.luce`, `linux.luce`, `linux_guard.luce`, `windows.luce`, fronted by the `pal/watch.luce` facade |
| `pal/win/` | Windows PAL modules: `fs/`, `host/`, `net/`, `kernel`, `paths`, `poll`, `signals`, `tls_roots`, with sibling facades `fs.luce`, `host.luce`, and `net.luce` beside `fs/`, `host/`, and `net/` |
| `poll/` | Readiness-queue backend and in-memory test layer (`poll.luce` facade) |
| `process/` | Cross-platform child-process spawn and stream-capture entry points (with `.Windows`/`.Wasm` guards and dispatch) alongside the POSIX spawn path (`capture/`, `process.luce` facade) |
| `signals/` | POSIX signal, SIGPIPE, and Linux TID handling with a test layer (`signals.luce` facade) |
| `win_process/` | Windows process launch, overlapped pipes, batching, and offline helpers (`argv_env.luce`, `batch.luce`, `pipes.luce`, `read_pipe.luce`, `run.luce`, `spawn.luce`) backing root `win_process.luce` |

## Top-level modules

- Filesystem: `fs.luce`
- Networking: `net.luce`, `dns.luce`, `ip.luce`, `socket_addr.luce`, `unix.luce`, `tls_roots.luce`, `darwin_tls_roots.luce`
- Async and shared I/O: `uring.luce`, `advise.luce`, `shared_map.luce`, `shared_rw_map.luce`, `timer_heap.luce`
- Processes and shell: `env.luce`, `sh.luce`, `read_pipe.luce`
- Terminal: `color.luce`
- Threads: `thread.luce` (`Threads`, `Thread<T>`, `ThreadId`; backed by `../rt/thread.luce`, excluded from `Host`)
- Runtime and capabilities: `caps.luce`, `telemetry.luce`, `clotmon.luce`, `swep.luce`, `width_ctl.luce`
- Other top-level services and facades: `host.luce`, `poll.luce`, `process.luce`, `signals.luce`, `win_process.luce`

Each root facade fronts the folder of the same name:

- `fs.luce` fronts `fs/`
- `host.luce` fronts `host/`
- `poll.luce` fronts `poll/`
- `process.luce` fronts `process/`
- `signals.luce` fronts `signals/`
- `win_process.luce` fronts `win_process/`

## `read_pipe.luce` layering

The three `read_pipe.luce` files are not duplicates (paths relative to `std/sys/`):

- `process/capture/read_pipe.luce` — defines `ReadPipeChild` and the cross-platform public entry points (`spawn_stdout_raw`, `ReadPipeChild.read_some`, `ReadPipeChild.close`, `ReadPipeChild.abort`, and `run_raw_inherit`), guarding `.Wasm`, dispatching `.Windows` to `win_process/read_pipe.luce`, and running POSIX inline
- `read_pipe.luce` — adds `ReadPipeChild.pid`, `ReadPipeChild.read_within`, and POSIX-only `read_fd_within` (`ENOSYS` on Windows and Wasm)
- `win_process/read_pipe.luce` — holds the private `win_*` Windows helpers, including `win_read_pipe_until` backing `read_within` (note `win_run_raw_inherit` runs with `iocp = 0` rather than IOCP)

## Test layers

`poll/test_layer.luce` and `signals/test_layer.luce` provide fake or test layers beside their services. Broader filesystem, environment, and network test and simulation layers live in `std/test/`, `std/sim/fs.luce`, `std/sim/env.luce`, and `std/sim/net.luce`.

## Check

```sh
luce check std/sys/
luce test std/sys/process_tests.luce   # narrow; use --all-reaching std/sys/ for the full folder
```
