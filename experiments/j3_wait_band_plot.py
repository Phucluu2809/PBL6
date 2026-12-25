"""Render the timing sweep and package its offline results."""
import csv
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT=Path(__file__).resolve().parents[1]/"runtime/j3_wait_band"


def main():
    with (OUT/"J3.csv").open(encoding="utf-8-sig") as f:
        cells={(int(r["wait"]),int(r["exposure"])):r for r in csv.DictReader(f)}
    assert len(cells)==651 and sum(int(r["cycle"])<240 for r in cells.values())==585
    ink,teal,gray="#14334a","#006756","#466377"
    fig=plt.figure(figsize=(15,9),facecolor="white")
    def label(x,y,s,size=12,c=ink,bold=False):
        fig.text(x,y,s,fontsize=size,color=c,weight="bold" if bold else "normal")
    label(.045,.953,"ROBONOSE    /    J3    •    04, 18, 19 VÀ 21 THÁNG 12",11,teal,True)
    label(.045,.895,"WAIT từ 38 đến 46 giây giữ đủ 11 cặp khi Exposure dài 113 giây",21,ink,True)
    label(.045,.853,"Baseline và Recovery cùng 40 giây. Mỗi cột là thời gian chờ sau khi đặt mẫu. Ô xám có tổng thời gian từ 4 phút trở lên.",11,gray)
    exposures=[100,103,105,107,109,111,113,116,118,120]
    for n,y in enumerate((.515,.122)):
        ax=fig.add_axes([.084,y,.858,.251])
        label(.045,y+.292,["01    Số cặp giữ đúng trong 11 cặp khi đăng ký và xác thực cùng WAIT",
                          "02    Số tổ hợp giữ đủ 11 cặp trong 121 tổ hợp khi hai mốc bắt đầu lệch độc lập ±5 giây"][n],14,ink,True)
        for j,e in enumerate(exposures):
            for i,w in enumerate(range(20,51)):
                r=cells[w,e]
                v=int(r["full_pm5" if n else "retained"])
                active=int(r["cycle"])<240
                color=("#f2f4f6" if not active else
                       (["#f9d0a9","#f5e3c5","#dcebea",teal][v-8] if not n else
                        plt.cm.BuGn(.05+.85*v/68)))
                ax.add_patch(Rectangle((i-.49,j-.48),.98,.96,fc=color,ec="none"))
                if active:
                    ax.text(i,j,str(v),ha="center",va="center",fontsize=9.3,
                            color="white" if (v>=48 if n else v==11) else ink)
                if (w,e) in [(40,116),(44,113)]:
                    ax.add_patch(Rectangle((i-.49,j-.48),.98,.96,fill=False,ec="#f29932",lw=2.1))
        ax.set(xlim=(-.5,30.5),ylim=(9.5,-.5))
        ax.set_xticks(range(31),range(20,51))
        ax.set_yticks(range(10),exposures)
        ax.tick_params(length=0,pad=6,colors=gray,labelsize=9.5)
        ax.spines[:].set_visible(False)
        ax.set_ylabel("Exposure (s)",color=gray)
        ax.text(1.008,-.078,"WAIT (s)",transform=ax.transAxes,color=gray,fontsize=9)
    label(.045,.048,"Viền cam đánh dấu hai cấu hình đạt 12/17 lượt. Các lần dịch mốc dùng lại cùng dữ liệu. Số tổ hợp không phải xác suất nhận diện.",10.5,gray)
    label(.045,.019,"J3 chỉ dùng đoạn đã thu đủ. Các độ dài Exposure cho cùng tập đặc trưng được gộp vào hàng ngắn nhất. Chưa tính thao tác thủ công.",10,gray)
    fig.savefig(OUT/"wait20_50.png",dpi=135)
    plt.close(fig)
    with ZipFile(OUT/"wait20_50.zip","w",compression=ZIP_DEFLATED) as z:
        for p in sorted(OUT.glob("*.csv"))+[OUT/"wait20_50.png"]:
            z.write(p,p.name)
        for p in [Path(__file__),Path(__file__).with_name("j3_wait_band.py")]:
            z.write(p,"experiments/"+p.name)
        z.writestr("README.txt","""Phát lại offline. Dùng web_model_python trong dự án gốc để chạy -B -m experiments.j3_wait_band rồi -B -m experiments.j3_wait_band_plot.
J3.csv chứa kết quả chính. Mỗi hàng là một cấu hình tính bằng giây. cycle gồm 40 giây nền, WAIT, Exposure và 40 giây hồi phục dự kiến, chưa tính thao tác tay. Recovery không dùng để tính điểm.
retained đếm 11 cặp ban đầu đúng. all17 đếm cả 17 lượt. test3 và hardware7 lần lượt là số đúng ngày 18 và 21. old_retained và old_all17 giữ nguyên mẫu đăng ký gốc.
full_pm1, full_pm2, full_pm5 đếm số tổ hợp còn đúng cả 11 cặp khi dịch thời điểm bắt đầu chấm của mẫu đăng ký và mẫu thử độc lập từng giây. Mẫu số tương ứng là 9, 25, 121. fixed_ref_pm5 chỉ dịch mẫu thử trên 11 vị trí. min là số cặp ít nhất giữ đúng. mean là trung bình trên cùng lưới. Dịch thời điểm bắt đầu cũng dịch điểm kết thúc.
Các file predictions ghi dự đoán tại từng mốc hoàn thành thêm một đoạn J3. Ví dụ 113, 114, 115 giây dùng cùng các đoạn nên chỉ ghi 113 giây.
So sánh thăm dò với equal_sensor chia đều tổng trọng số cho 5 kênh, smooth làm mượt ba đoạn kế nhau, relative chuẩn hóa biên độ toàn mẫu, mean_enrolled lấy trung bình các mẫu đăng ký có trước lượt thử. Phương án cuối thay đổi cách lập chuẩn.
Chỉ phiên 21/12 xác nhận đặt mẫu ngay đầu WAIT. Chưa thử trên thiết bị. Các cấu hình được chọn và so sánh trên cùng bộ dữ liệu. Mã nguồn cần dữ liệu, mô hình và các module khác trong dự án gốc.
""")
    with ZipFile(OUT/"wait20_50.zip") as z:
        assert z.testzip() is None


if __name__=="__main__":
    main()
