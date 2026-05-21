import polars as pl
import sqlite3
import re
from pathlib import Path


EXCEL_COLUMNS = [
    "RRU Name", "OEM", "Type", "frequency_band_Mhz", "RAT_tech_supported",
    "is_4g_5g_dss_supported", "ibw_Mhz", "obw_Mhz", "txt_rx_channel",
    "no_of_carriers_supported", "bandwidth_supported_Mhz", "output_power",
    "receiver_sensitivity", "frequency_range_for_AU", "Antenna Elements",
    "Polarization (°)", "Gain (dBi)", "EIRP (dBm)",
    "Horizontal Half-Power Beamwidth (°)", "Vertical Half-Power Beamwidth (°)",
    "Horizontal 10dB Beamwidth (°)", "Vertical 10dB Beamwidth (°)",
    "Horizontal beam sweeping range (°)", "Vertical beam sweeping range (°)",
    "Default Tilt  (°)", "RET Tilt Range  (°)", "Broadcast Beam Gain (dBi)",
    "Service Beam Gain (dBi)", "Power Type (AC/DC )", "Operating Voltage",
    "Dimensions (HxWxD)", "ETSI Average (W)", "ETSI Low (W)",
    "ETSI medium (W)", "ETSI Busy(W)", "ETSI Full (W)", "weight_Kg",
    "ETSI Average at 40 degrees", "Power Consumption per Module (@40%)",
    "Operating Temperature (°C)", "lower_operational_temperature",
    "higher_operational_temperature", "LTE Deep Sleep", "NR Deep Sleep",
    "Global GA", "EoS", "Wind Load",
    "Operating Wind Speed (km/h)", "Protection Rating", "Cooling Type",
    "Number of CPRI Ports", "CPRI Protocol Type", "CPRI Data Rate (Gbit/s)",
    "ORAN Supported", "Cloud RAN Supported", "ACLR", "Spurious Emission", "HW Gen"
]


def sanitize_col(col: str) -> str:
    """Convert column names to SQL-safe identifiers."""
    col = col.strip()
    col = re.sub(r"[^\w]", "_", col)
    col = re.sub(r"_+", "_", col)
    return col.strip("_").lower()


def excel_to_sqlite(excel_path: str, db_path: str) -> dict:
    """
    Reads Excel, processes with Polars, and writes to SQLite.

    airtel_bought logic: if a row exists in the Excel, the RRU is
    considered bought by Airtel. The existence check happens at lookup
    time in the pipeline (build_golden_schema_regex). No FTB/LTB
    columns are stored or processed.
    """

    # 1. Load data natively in Polars (only the columns we care about)
    df = pl.read_excel(excel_path, columns=EXCEL_COLUMNS)

    # 2. Strip whitespace from all string columns
    df = df.with_columns(
        pl.col(pl.Utf8).str.strip_chars()
    )

    # 3. Sanitize column names for SQL
    new_cols = [sanitize_col(c) for c in df.columns]
    df.columns = new_cols

    # 4. Write to SQLite (brief pandas bridge for sql write, avoids adbc dependency)
    conn = sqlite3.connect(db_path)
    df.to_pandas().to_sql(
        "radio_specs", conn,
        if_exists="replace",
        index=True,
        index_label="row_id"
    )

    # 5. Create useful indexes
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rru_name ON radio_specs(rru_name)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_oem    ON radio_specs(oem)")
    conn.commit()
    conn.close()

    return {
        "source": excel_path,
        "total_rows": df.height,
        "nokia_rows": df.filter(pl.col("oem").str.to_lowercase() == "nokia").height,
        "ericsson_rows": df.filter(pl.col("oem").str.to_lowercase() == "ericsson").height,
        "db_path": db_path,
        "status": "success"
    }
