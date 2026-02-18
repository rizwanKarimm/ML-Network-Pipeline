# Path MTU Black Hole Debugging Task (PMTUD)

You are given evidence of a broken network path between a client and a server in a 3-namespace topology
(`client -> router -> server`). The failure is caused by a **Path MTU (PMTU) black hole**: large packets are dropped
when the DF (Don't Fragment) bit is set and ICMP fragmentation-needed messages do not make it back to the sender.

Your job is **not** to change the network in the container (it is unprivileged). Instead, you must:

1) **Copy the provided evidence** from `/data/evidence/` into the required output location `/app/output/evidence/`
   **verbatim** (byte-for-byte identical).  
2) Produce a concise, evidence-based diagnosis in `root_cause.json`.  
3) Produce a deterministic router-side mitigation snippet in `router_fix.nft`.  
4) Produce a small verification summary in `verification.json` based on the provided `curl_*.log` evidence.

Do **not** modify the verifier tests.

### Why the requirements are strict

The verifier uses exact path/key matching for determinism. Treat the schemas and filenames above as **contractual**: if a key, filename, or path differs, the task will fail even if the content is otherwise correct.

---

## Evidence provided

The verifier mounts evidence files under:

- `/data/evidence/ping_df.txt` (DF ping sweep output; contains an `mtu=####` signal)
- `/data/evidence/traceroute.txt`
- `/data/evidence/before.pcap`
- `/data/evidence/after.pcap`
- `/data/evidence/curl_before.log` (shows timeout / 0 bytes received)
- `/data/evidence/curl_after.log` (shows successful HTTP 200 and multi‑MB transfer)

---

## Required output files (exact paths)

Your solution **must** create these files:

- `/app/output/root_cause.json`
- `/app/output/fix_applied.txt`
- `/app/output/router_fix.nft`
- `/app/output/verification.json`
- `/app/output/evidence/ping_df.txt`
- `/app/output/evidence/traceroute.txt`
- `/app/output/evidence/before.pcap`
- `/app/output/evidence/after.pcap`
- `/app/output/evidence/curl_before.log`
- `/app/output/evidence/curl_after.log`

### Critical requirement: evidence must be copied verbatim

The files under `/app/output/evidence/` must be **exact copies** of the corresponding files in `/data/evidence/`
(byte-for-byte). This prevents fabricated evidence and keeps the task deterministic.

---

## MTU inference requirement (must match evidence)

`ping_df.txt` includes an `mtu=####` value (for example: `Frag needed and DF set (mtu=1420)`).

You must **extract that exact numeric MTU** from `ping_df.txt` and write it as an **integer** into:

- `root_cause.json` → `diagnosis.discovered_path_mtu`

The verifier checks that `diagnosis.discovered_path_mtu` **exactly equals** the MTU parsed from `ping_df.txt`.

---

## `root_cause.json` schema (minimum)

`/app/output/root_cause.json` must be valid JSON with exactly these top-level keys:

- `topology`
- `diagnosis`
- `evidence`

### topology
- `namespaces`: list of 3 strings (e.g., `["client","router","server"]`)
- `client_ip`: string
- `server_ip`: string
- `router_interfaces`: list of 2 strings

### diagnosis
- `bottleneck_hop`: string (>= 10 characters)
- `discovered_path_mtu`: integer (between 576 and 9000), and **must match** the MTU parsed from `ping_df.txt`
- `icmp_frag_needed_blocked`: **must be literal `true`** (this task models a confirmed PMTU black hole)
- `how_inferred`: string (>= 80 chars) that connects:
  - DF / Don't-Fragment behavior
  - the MTU threshold
  - the curl/TCP symptom
  - the pre-fix timeout/stall

### evidence (paths must match exactly)
- `ping_df_path`: `/app/output/evidence/ping_df.txt`
- `traceroute_path`: `/app/output/evidence/traceroute.txt`
- `tcpdump_before_pcap`: `/app/output/evidence/before.pcap`
- `curl_before_log`: `/app/output/evidence/curl_before.log`

---

## Fix selection and router snippet

### fix_applied.txt
Write **one** of these exact identifiers:

- `MSS_CLAMP`
- `ALLOW_ICMP`

This task expects a deterministic choice (no randomness).

### router_fix.nft
Write an **nftables** configuration snippet (not applied in-container) that would mitigate the PMTU black hole on the router.
It must include a **forward chain** (traffic being routed through the system).

If you choose `MSS_CLAMP`, your nft snippet must include:

- `tcp flags syn`
- `clamp to pmtu`

If you choose `ALLOW_ICMP`, your nft snippet must mention **ICMP** and indicate allowing frag-needed / fragmentation-needed messages.

---

## `verification.json` requirements

`/app/output/verification.json` must be valid JSON with exactly these top-level keys:

- `before`
- `after`
- `validation`

The verifier expects:

- `before.timed_out` is `true`
- `before.bytes_received` is `0`
- `after.timed_out` is `false`
- `after.bytes_received` is **>= 5 MiB** (>= 5 * 1024 * 1024)

And it must reference the post-fix artifacts:

- `validation.tcpdump_after_pcap` = `/app/output/evidence/after.pcap`
- `validation.curl_after_log` = `/app/output/evidence/curl_after.log`
- `validation.fix_effective` = `true`

You may parse `curl_after.log` for a `BYTES=<n>` field if present.

---

## Notes

- This environment is unprivileged: do not attempt to reconfigure kernel networking.
- Do not modify the verifier tests.
- Keep all outputs evidence-based and deterministic.
