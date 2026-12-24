"""Central configuration for FLMAIDS experiments on Official CMU CERT r4.2."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "r4.2"                      # extracted official CERT r4.2 folder
ANSWERS_DIR = DATA_DIR / "answers"               # extracted answers.tar.bz2
ARCHIVE_R42 = DATA_DIR / "archives" / "r4.2.tar.bz2"
FEATURES_CSV = DATA_DIR / "features_r42_real.csv.gz"
RESULTS_DIR = ROOT / "results_real_r42"

SEED = 42

# ---- Feature engineering -------------------------------------------------
DATE_FMT = "%m/%d/%Y %H:%M:%S"
WORK_START, WORK_END = 8, 18            # outside [8,18) or weekend => after-hours
COMPANY_DOMAIN = "@dtaa.com"
CHUNKSIZE = 2_000_000                   # stream 14.5 GB http.csv (~28.4M rows) in 2M-row chunks
ROLLING_WINDOW = 14                     # per-user 14-day causal rolling baseline

# Domain-level matching (avoids false hits on random Wikipedia words in CERT URL paths)
DOMAIN_KEYWORDS = {
    "http_job": [
        "monster.com", "simplyhired.com", "job-hunt.org", "linkedin.com",
        "jobhuntersbible.com", "careerbuilder.com", "craigslist.org", "indeed.com",
    ],
    "http_competitor": [
        "lockheedmartin.com", "boeing.com", "raytheon.com", "northropgrumman.com", "harris.com",
    ],
    "http_cloud": [
        "dropbox", "drive.google", "box.com", "mega.", "wetransfer", "onedrive", "4shared", "mediafire",
    ],
    "http_leak": ["wikileaks.org"],
    "http_hack": [
        "keylog", "spectorsoft.com", "refog.com", "relytec.com",
        "softactivity.com", "webwatchernow.com", "best-spy-soft.com", "hack", "exploit",
    ],
}

# Columns that are metadata, not model features
META_COLS = ["user", "day", "org_unit", "label", "scenario"]

# Features that must NOT be log1p-transformed
NO_LOG_PREFIXES = ("dev_",)
NO_LOG = {"O", "C", "E", "A", "N", "first_logon_hour", "last_logoff_hour", "is_weekend", "is_it_admin"}

# ---- Data split ----------------------------------------------------------
SPLIT_MODE = "user_stratified"  # "user_stratified" (disjoint users, intact timelines) | "temporal" | "stratified"
TEST_SIZE = 0.20
VAL_SIZE = 0.125                # 0.125 of 80% = 10% val users (70% train / 10% val / 20% test users)

# ---- Centralized baseline: XGBoost ----------------------------------------
XGB_PARAMS = dict(
    n_estimators=350,
    max_depth=6,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=1,
    reg_lambda=1.0,
    tree_method="hist",
    eval_metric="aucpr",
    n_jobs=-1,
)

# ---- Federated XGBoost (FedXgbBagging & FedXgbCyclic) ---------------------
FL_XGB = dict(
    rounds=30,
    cyclic_cycles=8,        # 8 full cycles across 7 silos = 56 sequential boosting steps
    local_boost_round=1,
    max_depth=6,
    learning_rate=0.15,
    subsample=0.8,
    colsample_bytree=0.8,
    reg_lambda=1.0,
)

# ---- Federated Neural (MLP & Autoencoder) ---------------------------------
FL = dict(
    partition="org",        # "org" (6 real CERT r4.2 LDAP functional units) | "iid" | "dirichlet"
    num_clients=None,
    dirichlet_alpha=0.5,
    rounds=30,
    fraction_fit=1.0,
    local_epochs=2,
    batch_size=512,
    lr=1e-3,
    hidden=(128, 64),
    dropout=0.2,
    proximal_mu=0.05,
    server_lr=0.05,
    server_tau=1e-3,
    loss_type="focal",
    focal_alpha=0.92,
    focal_gamma=2.0,
    global_pos_weight=25.0,
)

# ---- Risk score & Adaptive Encryption Engine (AEE) ------------------------
RISK = dict(
    ewma_alpha=0.25,
    low=20.0,       # < 20:      Tier 1 (AES-128-GCM, cached session key)   -> ALLOW
    medium=45.0,    # 20 - 45:   Tier 2 (AES-256-GCM, ephemeral HKDF key)   -> ALLOW_MONITORED
    high=70.0,      # 45 - 70:   Tier 3 (Dual AES-256 + ChaCha20 + HMAC)    -> STEP_UP_MFA
                    # >= 70:     Tier 4 (DEK Revocation + Signed SOC Alert) -> DENY_LOCKDOWN
)

AEE = dict(
    payload_bytes=4096,          # 4 KB representative enterprise data-access record
    silo_guarded_pos_rate=0.003, # >= 0.3% silo positive rate -> upgrade FL update to Tier 2 (AES-256-GCM)
    silo_high_pos_rate=0.006,    # >= 0.6% silo positive rate -> upgrade FL update to Tier 3 (Dual-Layer AEAD)
)
