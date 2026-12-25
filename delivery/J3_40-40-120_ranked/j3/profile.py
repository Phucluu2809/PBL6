"""Fixed 1 Hz windows relative to the device's WAIT_EXPOSURE transition."""
import math

PROFILE = dict(name="J3_40-40-120", baseline_s=40, wait_s=40, exposure_s=120,
               sample_hz=1, anchor="WAIT_EXPOSURE")


def window(meta, rows, *, include_wait=False):
    starts = [p["start_mono_s"] for p in meta["intervals"] if p["phase"]==PROFILE["anchor"]]
    if len(starts)!=1:
        raise ValueError("Cần đúng một mốc WAIT_EXPOSURE trong metadata.")
    origin = round(1000*float(starts[0]))
    times = [float(r["mono_s"]) for r in rows]
    if not all(map(math.isfinite, times)):
        raise ValueError("Mốc thời gian không hợp lệ.")
    section = [(round(t*1000)-origin,r) for t,r in zip(times,rows)
               if -40000<=round(t*1000)-origin<160000]
    if [ms//1000 for ms,_ in section]!=list(range(-40,160)):
        raise ValueError("Cần 200 điểm liên tục từ 40 s trước WAIT đến hết giây 160 sau đầu WAIT.")
    if (float(meta["started_mono_s"])>origin/1000-40+.001 or
            float(meta["finished_mono_s"])<origin/1000+160-.001):
        raise ValueError("Khoảng thời gian của lượt không đủ cho cấu hình 40-40-120.")
    for i,(ms,row) in enumerate(section):
        phases = ("BASELINE",) if i<40 else ("WAIT_EXPOSURE","EXPOSURE")
        if row["phase"] not in phases or row["air_path_commanded"]!="SAMPLE" or float(row["pump_pwm_pct"])!=80:
            raise ValueError("Sai pha, đường khí hoặc PWM trong khoảng 40-40-120.")
        if i:
            prior,prev = section[i-1]
            if abs(ms-prior-1000)>101 or int(row["seq"])!=int(prev["seq"])+1:
                raise ValueError("Gián đoạn chuỗi đo trong khoảng 40-40-120.")
    parts=([r for _,r in section[:40]], [r for _,r in section[80:]])
    return (*parts,[r for _,r in section[40:80]]) if include_wait else parts
