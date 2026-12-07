"""Vyťahovanie dát z JSON záznamov (HV stability, I-V krivky)."""

from .i18n import tr
from .data_utils import extract_properties_map


# Vytiahne z HV stability záznamu prúdy (CURRENT, CURRENT_RMS), časovú os a parametre testu.
def extract_hv_stability_data(data):
    """
    Spracuje dáta pre HV stability test a vráti slovník:
    {
        "time_vals": list[float],
        "current_vals": list[float] | None,
        "current_rms_vals": list[float] | None,
        "xlabel": str,
        "ylabel": str,
        "set_voltage": Any,
        "test_time": Any,
        "interval": float,
        "ps_ilimit": float | None,
    }
    """
    if not isinstance(data, dict):
        return None

    results = data.get("results")
    props_map = extract_properties_map(data.get("properties"))

    current_vals = None
    current_rms_vals = None
    ylabel = "Current"

    # Prevedie zoznam na absolútne hodnoty čísel; neplatné hodnoty preskočí.
    def _to_float_list(raw):
        if not isinstance(raw, list):
            return None
        out = []
        for x in raw:
            if x is not None:
                try:
                    out.append(abs(float(x)))
                except (TypeError, ValueError):
                    pass
        return out if out else None

    if isinstance(results, dict):
        for k, v in results.items():
            ku = str(k).upper()
            if ku in ("CURRENT_RMS", "I_RMS", "RMS_CURRENT"):
                current_rms_vals = _to_float_list(v)
            elif ku in ("CURRENT", "I", "PS_CURRENT", "HV_CURRENT"):
                current_vals = _to_float_list(v)
    elif isinstance(results, list):
        for item in results:
            if not isinstance(item, dict):
                continue
            code = str(item.get("code", "")).upper()
            name = str(item.get("name", ""))
            val = item.get("value")
            if code in ("CURRENT_RMS", "I_RMS", "RMS_CURRENT"):
                current_rms_vals = _to_float_list(val)
            elif code in ("CURRENT", "I", "PS_CURRENT", "HV_CURRENT"):
                current_vals = _to_float_list(val)
                if name:
                    ylabel = name

    if current_vals is None and current_rms_vals is None:
        return None

    n_pts = max(
        len(current_vals) if current_vals else 0,
        len(current_rms_vals) if current_rms_vals else 0,
    )

    interval_raw = props_map.get("MEASUREMENT_INTERVAL")
    try:
        interval_val = float(interval_raw) if interval_raw is not None else 1.0
        if interval_val <= 0:
            interval_val = 1.0
    except (TypeError, ValueError):
        interval_val = 1.0

    time_vals = [i * interval_val for i in range(n_pts)]

    ilimit_raw = props_map.get("PS_ILIMIT")
    try:
        ilimit_val = float(ilimit_raw) if ilimit_raw is not None else None
    except (TypeError, ValueError):
        ilimit_val = None

    return {
        "time_vals": time_vals,
        "current_vals": current_vals,
        "current_rms_vals": current_rms_vals,
        "xlabel": "Time [s]",
        "ylabel": ylabel,
        "set_voltage": props_map.get("SET_VOLTAGE"),
        "test_time": props_map.get("TEST_TIME"),
        "interval": interval_val,
        "ps_ilimit": ilimit_val,
    }


# Rozpozná, či ide o záznam HV stability testu.
def is_hv_stability_record(data, filename=""):
    """Rozpozná, či ide o HV stability záznam."""
    if not isinstance(data, dict):
        return False
    tt = data.get("testType")
    tt_str = ""
    if isinstance(tt, dict):
        tt_str = f"{tt.get('code', '')} {tt.get('name', '')}".upper()
    elif isinstance(tt, str):
        tt_str = tt.upper()

    if "STABILITY" in tt_str or "HVSTABILITY" in tt_str or "STABILITY" in filename.upper():
        return True

    results = data.get("results")
    if isinstance(results, dict):
        keys_upper = {str(k).upper() for k in results.keys()}
        if "CURRENT_RMS" in keys_upper or ("CURRENT" in keys_upper and "VOLTAGE" not in keys_upper):
            return True

    return False


# Prevedie hodnotu "passed" z JSON-u na True / False / None (neznáme).
def _to_pass(value):
    if value is True or str(value).lower() == "true":
        return True
    if value is False or str(value).lower() == "false":
        return False
    return None


# Prevedie zoznam na absolútne hodnoty (záporný prúd sa preklopí do kladnej časti), voliteľne ho prenásobí.
def _abs_float_list(raw, scale=1.0):
    """Vráti zoznam absolútnych hodnôt (záporný prúd sa preklopí do kladnej časti)."""
    out = []
    for x in raw:
        try:
            out.append(abs(float(x)) * scale)
        except (TypeError, ValueError):
            out.append(float("nan"))
    return out


# Z 'results' vytiahne napätie, prúd (absolútne hodnoty), VBD a popisy osí pre I-V graf.
def extract_iv_data_from_results(results_list):
    """
    Spracuje výsledky z JSONu a vráti tuple:
    (voltage_vals, current_vals, vbd_val, xlabel, ylabel)
    Napätie preklápa na absolútnu hodnotu a RHD ignoruje.
    """
    voltage_vals = None
    current_vals = None
    vbd_val = None

    xlabel = "Voltage [V]"
    ylabel = "Current [nA]"

    if not isinstance(results_list, list):
        return None, None, None, xlabel, ylabel

    for item in results_list:
        if not isinstance(item, dict):
            continue

        code = str(item.get("code", "")).upper()
        name = str(item.get("name", ""))
        val = item.get("value")

        if code in ("VOLTAGE", "V") and isinstance(val, list):
            voltage_vals = []
            for x in val:
                try:
                    voltage_vals.append(abs(float(x)))
                except (TypeError, ValueError):
                    pass
            if name:
                xlabel = name

        elif code in ("CURRENT", "I") and isinstance(val, list):
            current_vals = _abs_float_list(val)
            if name:
                ylabel = name
        elif code in ("PS_CURRENT", "PS_I") and isinstance(val, list) and current_vals is None:
            if "[UA]" in name.upper() or "uA" in name:
                current_vals = _abs_float_list(val, 1000.0)
                ylabel = tr("plot_ylabel_ps")
            else:
                current_vals = _abs_float_list(val)
                ylabel = name or "PS Current"

        elif code == "VBD":
            if isinstance(val, (int, float)) and abs(val) < 1e6:
                vbd_val = abs(val)
            else:
                vbd_val = None

    return voltage_vals, current_vals, vbd_val, xlabel, ylabel
