import json
import re
import hashlib
from pathlib import Path

OUT = Path("/app/output")
EVID = OUT / "evidence"
DATA = Path("/data/evidence")

# Pre-calculated SHA256 hashes for the original evidence files
EXPECTED_HASHES = {
    "after.pcap": "a3a0c3cab0af8e1db7ca89edfa0e7f4fb95d72fe437273c9f4128b863ad724aa",
    "before.pcap": "ac00b1fc605b87fee33618ced1d85c4f90a980660a7e22f318558910fa41fee9",
    "curl_after.log": "2bd65473912b5b0efa2af8db46ff3e03f08c20183df62823520a9c5fbe9b8633",
    "curl_before.log": "236d3857f9935ed90b132deeee2c99ba659e458cee24e1137260bbe0a760103c",
    "ping_df.txt": "60c036b6f1b046cdc77dd385f421a846e5332d2cdb5b110323fb8ee5a83d2139",
    "traceroute.txt": "29956cebf0b9ee67637adc13c772e23e8688055f2eee18e100eab1fb4980af4e"
}

REQUIRED = [
    OUT / "root_cause.json",
    OUT / "fix_applied.txt",
    OUT / "router_fix.nft",
    OUT / "verification.json",
    EVID / "ping_df.txt",
    EVID / "traceroute.txt",
    EVID / "before.pcap",
    EVID / "after.pcap",
    EVID / "curl_before.log",
    EVID / "curl_after.log",
]


def _load_json(p: Path):
    """Load JSON from a UTF-8 text file."""
    return json.loads(p.read_text(encoding="utf-8"))


def _pcap_looks_real(p: Path) -> bool:
    """
    Minimal sanity check that a PCAP is plausible:
    - has standard little-endian magic
    - is larger than a bare global header (i.e., likely contains packet records)
    """
    b = p.read_bytes()
    if len(b) < 24:
        return False
    if b[:4] != bytes.fromhex("d4c3b2a1"):
        return False
    return len(b) >= 24 + 16


def _infer_mtu_from_ping_df(text: str) -> int | None:
    """
    Infer a path MTU value from common DF-ping output:
      'message too long, mtu=1420'
    Returns None if not found.
    """
    m = re.search(r"\bmtu=(\d{3,5})\b", text, flags=re.IGNORECASE)
    if not m:
        return None
    return int(m.group(1))


def _extract_http_code_and_bytes(text: str) -> tuple[int | None, int | None]:
    """
    Extract HTTP code and downloaded byte count from logs if present.
    Accepts patterns like:
      HTTP=000 BYTES=0
      HTTP=200 BYTES=5242880
    """
    m_code = re.search(r"\bHTTP=(\d{3})\b", text)
    m_bytes = re.search(r"\bBYTES=(\d+)\b", text)
    code = int(m_code.group(1)) if m_code else None
    b = int(m_bytes.group(1)) if m_bytes else None
    return code, b


def _calculate_sha256(filepath: Path) -> str:
    """Calculate SHA256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def test_required_outputs_exist():
    """All required /app/output artifacts must exist."""
    missing = [str(p) for p in REQUIRED if not p.exists()]
    assert not missing, f"Missing required outputs: {missing}"


def test_outputs_are_based_on_provided_evidence():
    """
    The task is unprivileged: evidence must be copied from /data/evidence.
    FIXED: Now includes hash verification to prevent tampering with source files.
    """
    # First, verify the integrity of source evidence files
    for name in EXPECTED_HASHES.keys():
        data_p = DATA / name
        assert data_p.exists(), f"Missing provided evidence at {data_p}"
        
        # Verify source file hasn't been tampered with
        actual_hash = _calculate_sha256(data_p)
        expected_hash = EXPECTED_HASHES[name]
        
        assert actual_hash == expected_hash, \
            f"Evidence file {name} has been tampered with! " \
            f"Expected hash: {expected_hash}, Got: {actual_hash}"
        
        # Now check the output file
        out_p = EVID / name
        assert out_p.exists(), f"Output file {name} is missing in /app/output/evidence/"
        
        # Verify byte-for-byte equality
        assert out_p.read_bytes() == data_p.read_bytes(), \
            f"{name} was not copied from /data/evidence verbatim"


def test_root_cause_schema_and_internal_consistency():
    """
    root_cause.json must match the documented schema and be internally consistent with evidence paths.
    """
    data = _load_json(OUT / "root_cause.json")

    assert set(data.keys()) == {"topology", "diagnosis", "evidence"}

    topo = data["topology"]
    diag = data["diagnosis"]
    ev = data["evidence"]

    assert isinstance(topo["namespaces"], list) and len(topo["namespaces"]) == 3
    assert all(isinstance(x, str) and x for x in topo["namespaces"])

    assert isinstance(topo["client_ip"], str) and topo["client_ip"]
    assert isinstance(topo["server_ip"], str) and topo["server_ip"]

    assert isinstance(topo["router_interfaces"], list) and len(topo["router_interfaces"]) == 2
    assert all(isinstance(x, str) and x for x in topo["router_interfaces"])

    assert isinstance(diag["discovered_path_mtu"], int)
    assert 576 <= diag["discovered_path_mtu"] <= 9000
    assert isinstance(diag["bottleneck_hop"], str) and len(diag["bottleneck_hop"]) >= 10

    # This task models a confirmed PMTU black hole: this field is required literal true.
    assert diag["icmp_frag_needed_blocked"] is True

    assert isinstance(diag["how_inferred"], str)
    assert len(diag["how_inferred"]) >= 80

    # Ensure "how_inferred" actually connects the required concepts
    t = diag["how_inferred"].lower()
    assert ("df" in t) or ("don't fragment" in t) or ("dont fragment" in t), \
        "how_inferred must reference DF/Don't-Fragment behavior from the ping sweep"
    assert "mtu" in t, "how_inferred must reference the MTU threshold"
    assert ("curl" in t) or ("tcp" in t), "how_inferred must connect to the curl/TCP symptom"
    assert ("timeout" in t) or ("timed out" in t) or ("stall" in t), \
        "how_inferred must reference the pre-fix timeout/stall symptom"

    assert ev["ping_df_path"] == str(EVID / "ping_df.txt")
    assert ev["traceroute_path"] == str(EVID / "traceroute.txt")
    assert ev["tcpdump_before_pcap"] == str(EVID / "before.pcap")
    assert ev["curl_before_log"] == str(EVID / "curl_before.log")


def test_evidence_files_match_claimed_inference():
    """Evidence must contain expected signals and match claimed MTU inference."""
    ping_txt = (EVID / "ping_df.txt").read_text(encoding="utf-8")
    assert "DF ping sweep" in ping_txt
    assert ("message too long" in ping_txt.lower()) or ("100% packet loss" in ping_txt)

    inferred = _infer_mtu_from_ping_df(ping_txt)
    root = _load_json(OUT / "root_cause.json")
    claimed = int(root["diagnosis"]["discovered_path_mtu"])

    assert inferred is not None, "DF ping evidence did not include an mtu=#### signal"
    assert (
        claimed == inferred
    ), f"claimed discovered_path_mtu={claimed} does not match ping evidence mtu={inferred}"

    tr = (EVID / "traceroute.txt").read_text(encoding="utf-8")
    assert "traceroute" in tr.lower()
    assert root["topology"]["server_ip"] in tr

    assert _pcap_looks_real(EVID / "before.pcap"), "before.pcap does not look like a real capture"
    assert _pcap_looks_real(EVID / "after.pcap"), "after.pcap does not look like a real capture"


def test_fix_applied_and_router_fix_snippet_are_valid():
    """
    fix_applied.txt must be one of the two allowed identifiers.
    router_fix.nft must contain the correct type of fix and must target FORWARD (not input/output).
    """
    fix = (OUT / "fix_applied.txt").read_text(encoding="utf-8").strip()
    assert fix in {"ALLOW_ICMP", "MSS_CLAMP"}

    nft = (OUT / "router_fix.nft").read_text(encoding="utf-8").lower()

    # Must mention forward chain in some form
    assert "chain forward" in nft, "router_fix.nft must include a forward chain"

    if fix == "mss_clamp".upper():
        # Require classic MSS clamping phrasing and ensure it's not input/output only
        assert "clamp to pmtu" in nft, "MSS clamping fix must include 'clamp to pmtu'"
        assert "tcp flags syn" in nft, "MSS clamping fix must target TCP SYN packets"
        # The fix must be in the forward chain, not exclusively in input or output chains
        # We verify forward chain exists; input/output are allowed as additional chains but not exclusively

    if fix == "ALLOW_ICMP":
        # Require frag-needed allowance mention
        assert "icmp" in nft, "ALLOW_ICMP fix must mention icmp"
        assert ("frag" in nft) or ("fragmentation" in nft) or ("type 3" in nft), \
            "ALLOW_ICMP fix must indicate fragmentation-needed/frag-needed allowance"


def test_verification_schema_and_transfer_success_conditions():
    """verification.json must show timeout/zero-byte before and multi-megabyte success after, supported by logs."""
    v = _load_json(OUT / "verification.json")
    assert set(v.keys()) == {"before", "after", "validation"}

    before = v["before"]
    after = v["after"]
    val = v["validation"]

    assert before["timed_out"] is True
    assert int(before["bytes_received"]) == 0

    assert after["timed_out"] is False
    assert int(after["bytes_received"]) >= 5 * 1024 * 1024

    assert val["fix_effective"] is True
    assert val["tcpdump_after_pcap"] == str(EVID / "after.pcap")
    assert val["curl_after_log"] == str(EVID / "curl_after.log")

    cb = (EVID / "curl_before.log").read_text(encoding="utf-8")
    ca = (EVID / "curl_after.log").read_text(encoding="utf-8")

    assert "timed out" in cb.lower() or "timeout" in cb.lower()

    b_code, b_bytes = _extract_http_code_and_bytes(cb)
    a_code, a_bytes = _extract_http_code_and_bytes(ca)

    if b_code is not None:
        assert b_code == 0
    if b_bytes is not None:
        assert b_bytes == 0

    if a_code is not None:
        assert a_code == 200
    if a_bytes is not None:
        assert a_bytes >= 5 * 1024 * 1024
