"""Export the frozen pairwise scorer and its dependencies without trial data."""

from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
NAME = "ROBONOSE_FIXED_PAIRWISE"
MODEL_DIR = "models/rescnn64/20261119_053351_6b8717"
FIXED = "models/ensemble/gallery_fixed_bme/fixed_z_bme.pt"
ENGINE_FILES = {
    "models_v2": ("__init__.py", "baseline.py", "improve.py", "learned.py"),
    "models_v3": ("__init__.py", "coffee.py", "identity.py", "smoothing.py", "identity_corrector.pt"),
    "models_v4": ("__init__.py", "coffee.py", "identity.py", "identity_ensemble.pt"),
    "models_v5": ("__init__.py", "benchmark_head_features.py", "december.py", "encoder.py", "final.py",
                  "final_report.py", "preprocessing.py"),
    "robonose_s3": ("__init__.py", "config.py", "ensemble.py", "inference.py", "rescnn64.py", "schema.py", "signals.py"),
    "robonose_s3/coffee_detection": ("__init__.py", "ml.py"),
    "scripts": ("benchmark_baseline_v5.py", "benchmark_learned_ensemble.py", "benchmark_models_preprocessing.py",
                "benchmark_robust_ensemble.py", "benchmark_siamese_triplet.py", "benchmark_three_model_ensemble.py",
                "clean_with_v3.py", "compare_ensemble_trials.py"),
    MODEL_DIR: ("artifact.json", "model.json", "model.pt", "report.json", "training_history.json"),
}

README = """# RoboNose Fixed Z · Đối sánh từng cặp

`model/fixed_z_pairwise.pt` chứa trọng số gộp 8/66/26, chuẩn hóa điểm và các tham số tiền xử lý đã khóa. Bộ mã hóa ResCNN64 và checkpoint V3/V4 nằm trong `_engine`. Giữ nguyên cấu trúc thư mục khi chuyển sang máy khác.

Một mẫu tham chiếu và năm ứng viên tạo ra năm dòng theo thứ tự đầu vào. Mỗi lần gọi model chỉ dùng đúng hai lượt của cặp đó. Kết quả gồm `score` Fixed Z và ba điểm thành phần V3, V4, Features36. Điểm cao hơn biểu thị độ khớp cao hơn trên thang Fixed Z. Điểm có thể âm hoặc lớn hơn 1.

## Cài đặt và chạy

Dùng Python 3.11. Gói đã kiểm tra với PyTorch CPU 2.15.0, NumPy 2.4.6 và Matplotlib 3.11.2.

```powershell
python -m pip install -r requirements.txt
python .\\compare_pairs.py --reference "C:\\Trials\\Tai_xacminh" --candidates "C:\\Trials\\Mau_1" "C:\\Trials\\Mau_2" "C:\\Trials\\Mau_3" "C:\\Trials\\Mau_4" "C:\\Trials\\Mau_5" --csv .\\ket_qua.csv
```

Mỗi đầu vào là thư mục lượt đo hoàn chỉnh có `metadata.json` và `raw.csv`, hoặc đường dẫn thẳng đến `raw.csv`. Công cụ đọc bản export RoboNose dataset-v1 với 60 điểm baseline và 120 điểm exposure. Mẫu phải thỏa cấu hình và kiểm tra chất lượng của checkpoint. JSON được in ra terminal. `--csv` là tùy chọn và ghi thêm một bảng mở được bằng Excel. Mẫu bị bỏ qua có lý do trong `skipped_candidates` của JSON.

`SHA256SUMS.json` ghi mã kiểm tra của model và mã nguồn được đóng gói. Thư mục gói chỉ chứa code và artifact model.
"""


def main():
    output = ROOT / NAME
    mappings = {"compare_pairs.py": "scripts/run_fixed_pairwise.py", "model/fixed_z_pairwise.pt": FIXED}
    for directory, filenames in ENGINE_FILES.items():
        for name in filenames:
            path = f"{directory}/{name}"
            mappings[f"_engine/{path}"] = path
    for target, source in mappings.items():
        path = output / target
        path.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / source, path)

    (output / "README.md").write_text(README, encoding="utf-8")
    (output / "requirements.txt").write_text(
        "--extra-index-url https://download.pytorch.org/whl/cpu\ntorch==2.15.0+cpu\nnumpy==2.4.6\nmatplotlib==3.11.2\n",
        encoding="utf-8",
    )
    included = sorted([*mappings, "README.md", "requirements.txt"])
    sums = {name: sha256((output / name).read_bytes()).hexdigest() for name in included}
    (output / "SHA256SUMS.json").write_text(json.dumps(sums, indent=2) + "\n", encoding="utf-8")
    archive = ROOT / f"{NAME}.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zipped:
        for name in [*included, "SHA256SUMS.json"]:
            zipped.write(output / name, f"{NAME}/{name}")
    print(f"{archive}: {len(included) + 1} files")


if __name__ == "__main__":
    main()
