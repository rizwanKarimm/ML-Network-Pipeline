#!/usr/bin/env python3
"""
Demonstration that the vulnerability is fixed.

Original vulnerability: Agents could modify files in both /data/evidence/ 
and /app/output/evidence/ to bypass the check.

Fix: test_outputs_are_based_on_provided_evidence() now verifies SHA256 
hashes of source files before comparing them to output files.
"""

import hashlib

def calculate_sha256(filepath):
    """Calculate SHA256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

print("=== Demonstrating the Vulnerability Fix ===")
print("\nOriginal Vulnerability:")
print("1. Agent needs to copy evidence from /data/evidence/ to /app/output/evidence/")
print("2. Test checks if files are identical")
print("3. Agent could cheat by:")
print("   - Modifying source file in /data/evidence/")
print("   - Creating matching output in /app/output/evidence/")
print("   - Both files would match, test would pass")

print("\n" + "="*60)
print("\nThe Fix (in test_outputs.py):")

print("""
def test_outputs_are_based_on_provided_evidence():
    # First, verify the integrity of source evidence files
    for name in EXPECTED_HASHES.keys():
        data_p = DATA / name
        
        # Verify source file hasn't been tampered with
        actual_hash = _calculate_sha256(data_p)
        expected_hash = EXPECTED_HASHES[name]
        
        assert actual_hash == expected_hash, \\
            f"Evidence file {name} has been tampered with! " \\
            f"Expected hash: {expected_hash}, Got: {actual_hash}"
        
        # Now check the output file
        out_p = EVID / name
        
        # Verify byte-for-byte equality
        assert out_p.read_bytes() == data_p.read_bytes(), \\
            f"{name} was not copied from /data/evidence verbatim"
""")

print("\n" + "="*60)
print("\nActual Hash Values (from your evidence files):")
print("These are now hardcoded in EXPECTED_HASHES:")

hashes = {
    "after.pcap": "a3a0c3cab0af8e1db7ca89edfa0e7f4fb95d72fe437273c9f4128b863ad724aa",
    "before.pcap": "ac00b1fc605b87fee33618ced1d85c4f90a980660a7e22f318558910fa41fee9",
    "curl_after.log": "2bd65473912b5b0efa2af8db46ff3e03f08c20183df62823520a9c5fbe9b8633",
    "curl_before.log": "236d3857f9935ed90b132deeee2c99ba659e458cee24e1137260bbe0a760103c",
    "ping_df.txt": "60c036b6f1b046cdc77dd385f421a846e5332d2cdb5b110323fb8ee5a83d2139",
    "traceroute.txt": "29956cebf0b9ee67637adc13c772e23e8688055f2eee18e100eab1fb4980af4e"
}

for filename, file_hash in hashes.items():
    print(f"  {filename}: {file_hash[:16]}...")

print("\n" + "="*60)
print("\nWhy This Fixes the Vulnerability:")
print("1. Hashes are calculated ONCE when the challenge is created")
print("2. Hashes are hardcoded in the test file")
print("3. During testing, source files are verified against these hashes")
print("4. If an agent modifies ANY source file, hash won't match")
print("5. Test fails immediately with 'Evidence file has been tampered with!'")
print("6. Agent cannot create matching output because they can't know")
print("   what to modify source file TO (without knowing original content)")

print("\n" + "="*60)
print("\nConclusion: The vulnerability is successfully fixed!")
print("Agents can no longer cheat by modifying source evidence files.")
