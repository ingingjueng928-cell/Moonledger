import streamlit as st
import hashlib
import json
from datetime import datetime, timezone

st.set_page_config(page_title="MoonLedger", page_icon="🌙", layout="wide")

def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def block_hash(index, timestamp, records, previous_hash, nonce):
    payload = {
        "index": index,
        "timestamp": timestamp,
        "records": records,
        "previous_hash": previous_hash,
        "nonce": nonce,
    }
    return hashlib.sha256(canonical(payload).encode("utf-8")).hexdigest()

def make_block(index, records, previous_hash, difficulty=3):
    timestamp = datetime.now(timezone.utc).isoformat()
    nonce = 0
    prefix = "0" * difficulty
    while True:
        digest = block_hash(index, timestamp, records, previous_hash, nonce)
        if digest.startswith(prefix):
            return {
                "index": index,
                "timestamp": timestamp,
                "records": records,
                "previous_hash": previous_hash,
                "nonce": nonce,
                "hash": digest,
            }
        nonce += 1

def create_genesis():
    return make_block(0, [{"type": "GENESIS", "message": "MoonLedger begins."}], "0" * 64, 3)

def validate_chain(chain, difficulty=3):
    if not chain:
        return False, "The chain is empty."
    if chain[0]["index"] != 0 or chain[0]["previous_hash"] != "0" * 64:
        return False, "Genesis block is invalid."
    for i, block in enumerate(chain):
        expected = block_hash(
            block["index"], block["timestamp"], block["records"],
            block["previous_hash"], block["nonce"]
        )
        if block["hash"] != expected:
            return False, f"Block #{i} has been changed: its hash no longer matches."
        if not block["hash"].startswith("0" * difficulty):
            return False, f"Block #{i} does not satisfy the proof-of-work rule."
        if i > 0:
            if block["index"] != chain[i-1]["index"] + 1:
                return False, f"Block #{i} has an invalid index."
            if block["previous_hash"] != chain[i-1]["hash"]:
                return False, f"Block #{i} does not link to the previous block."
    return True, "All blocks and links are valid."

if "chain" not in st.session_state:
    st.session_state.chain = [create_genesis()]
if "pending" not in st.session_state:
    st.session_state.pending = []

st.markdown("""
<div style="padding: 8px 0 18px 0">
  <div style="font-size:13px;letter-spacing:4px;color:#9aa8c7">BLOCKCHAIN TECHNOLOGY DEMONSTRATOR</div>
  <h1 style="font-size:42px;margin:4px 0;color:#e9edff">🌙 MoonLedger</h1>
  <div style="color:#9aa8c7">A transparent, tamper-evident digital record book.</div>
</div>
""", unsafe_allow_html=True)

chain = st.session_state.chain
valid, message = validate_chain(chain)
c1, c2, c3 = st.columns(3)
c1.metric("Blocks in chain", len(chain))
c2.metric("Pending records", len(st.session_state.pending))
c3.metric("Integrity check", "VALID" if valid else "FAILED")

if valid:
    st.success("✓ " + message)
else:
    st.error("⚠ " + message)

tab1, tab2, tab3, tab4 = st.tabs(["Add a record", "Explore blocks", "Tamper test", "How it works"])

with tab1:
    st.subheader("Add a record to the ledger")
    st.write("Records are collected first, then committed together into a new block.")
    with st.form("record_form", clear_on_submit=True):
        record_type = st.selectbox("Record type", ["Note", "Agreement", "Asset record", "Certificate", "Other"])
        title = st.text_input("Record title", placeholder="e.g. Library book returned")
        details = st.text_area("Record details", placeholder="Enter non-sensitive demo information...")
        submitted = st.form_submit_button("Add to pending records", use_container_width=True)
        if submitted:
            if not title.strip() or not details.strip():
                st.warning("Please enter both a title and details.")
            else:
                st.session_state.pending.append({
                    "type": record_type,
                    "title": title.strip(),
                    "details": details.strip(),
                    "created_at": datetime.now(timezone.utc).isoformat()
                })
                st.success("Record added to the pending list.")

    if st.session_state.pending:
        st.markdown("#### Pending records")
        for n, rec in enumerate(st.session_state.pending, 1):
            st.write(f"**{n}. {rec['title']}** · {rec['type']}")
        if st.button("Commit pending records into a block", type="primary", use_container_width=True):
            if not validate_chain(st.session_state.chain)[0]:
                st.error("The chain is invalid. Reset it before adding more blocks.")
            else:
                previous = st.session_state.chain[-1]["hash"]
                new_block = make_block(len(st.session_state.chain), st.session_state.pending.copy(), previous)
                st.session_state.chain.append(new_block)
                st.session_state.pending.clear()
                st.success(f"Block #{new_block['index']} mined and added.")
                st.rerun()
    else:
        st.info("No pending records yet.")

with tab2:
    st.subheader("Blockchain explorer")
    st.write("Each block contains records, a timestamp, a proof-of-work nonce, its own hash, and the previous block's hash.")
    for block in reversed(st.session_state.chain):
        with st.expander(f"Block #{block['index']}  ·  {block['hash'][:18]}…", expanded=(block["index"] == len(st.session_state.chain)-1)):
            a, b = st.columns(2)
            a.caption("BLOCK HASH")
            a.code(block["hash"])
            b.caption("PREVIOUS BLOCK HASH")
            b.code(block["previous_hash"])
            st.caption(f"Timestamp: {block['timestamp']}  |  Nonce: {block['nonce']}")
            st.markdown("**Records in this block**")
            st.json(block["records"])

    st.download_button(
        "Export blockchain as JSON",
        data=json.dumps(st.session_state.chain, indent=2, ensure_ascii=False),
        file_name="moonledger_chain.json",
        mime="application/json",
        use_container_width=True
    )

with tab3:
    st.subheader("Tamper-resistance demonstration")
    st.write("This deliberately changes a record in the latest block without recalculating its hash. The integrity check should fail.")
    st.warning("This is a demonstration. It changes only the in-memory demo chain; use Reset demo chain to restore it.")
    if st.button("Simulate changing the latest block", use_container_width=True):
        latest = st.session_state.chain[-1]
        if not latest["records"]:
            latest["records"].append({"type": "TEST", "message": "Added tampering test"})
        else:
            latest["records"][0]["message"] = "THIS RECORD WAS ALTERED"
            latest["records"][0]["details"] = "THIS RECORD WAS ALTERED"
        st.rerun()
    now_valid, now_message = validate_chain(st.session_state.chain)
    if now_valid:
        st.info("The chain currently passes validation. Run the tamper test to see what happens.")
    else:
        st.error("Tampering detected: " + now_message)
    if st.button("Reset demo chain", type="secondary", use_container_width=True):
        st.session_state.chain = [create_genesis()]
        st.session_state.pending = []
        st.success("Demo chain reset.")
        st.rerun()

with tab4:
    st.subheader("The technology, explained")
    st.markdown("""
**1. Hashing**  
Each block is converted into a consistent string and processed with SHA-256. Even a tiny change produces a different hash.

**2. Linking blocks**  
Every new block stores the previous block's hash. This creates a chain: changing an older block breaks the link to the next one.

**3. Proof of work**  
Before a block is accepted, the app searches for a nonce that makes its hash start with three zeroes. This is a small educational mining puzzle.

**4. Validation**  
The validator recalculates hashes, checks the proof-of-work rule, and confirms that every block points to the previous block.

**Important limitation**  
This version is a single-computer demonstration. It shows core blockchain mechanisms, but it is not a distributed network: multiple independent computers are not yet sharing consensus. It is not designed for real records, personal data, money, or production use.
""")

st.divider()
st.caption("MoonLedger · Educational prototype · Private demo data only")
