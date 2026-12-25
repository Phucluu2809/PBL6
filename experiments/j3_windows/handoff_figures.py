"""Static pipeline and measured validation summaries for the Markdown guide."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from verify_handoff import HAND,read
import sys
flexible='--single' in sys.argv
if flexible:
    HAND=HAND.with_name('RoboNose_J3_55')
OUT=HAND/'images'
OUT.mkdir(exist_ok=True)
navy='#12324A'
green='#007A70'
orange='#B84F22'
gray='#486174'
plt.rcParams.update({'text.color':navy,'axes.labelcolor':gray,'xtick.color':gray,'ytick.color':gray,
                     'font.family':'DejaVu Sans','font.size':11})
fig,ax=plt.subplots(figsize=(13,6.5))
fig.subplots_adjust(0,0,1,1)
ax.set(xlim=(0,13),ylim=(0,6.5))
ax.axis('off')
def box(x,y,w,title,sub,color=navy,fill='#EFF4F8'):
    ax.add_patch(FancyBboxPatch((x,y),w,1.28,boxstyle='round,pad=0.04,rounding_size=.11',fc=fill,ec='none'))
    ax.text(x+.17,y+.95,title,color=color,weight='bold',fontsize=12.2,va='center')
    ax.text(x+.17,y+.46,sub,fontsize=10.4,va='center',linespacing=1.4)
def arrow(x,y,x2,y2):
    ax.annotate('',(x2,y2),(x,y),arrowprops=dict(arrowstyle='-|>',color='#6F8998',lw=1.7,mutation_scale=14))
ax.text(.38,6.03,'RoboNose  /  J3 only_time + L2',fontsize=19,weight='bold')
ax.text(.38,5.63,('Mỗi phiên có từ 2 người.' if flexible else 'Mỗi phiên có ba người.')+'  Chỉ lưu một chuẩn mỗi người.  Mỗi lượt thử được dự đoán độc lập.',color=gray)
ax.text(.38,5.1,'01    ĐĂNG KÝ',weight='bold',color=green)
box(.4,3.51,3.35,'Mẫu đã xác nhận','Nền 60 giây, tiếp xúc 120 giây\nA0, A1, A2, A3 và gas')
box(4.1,3.51,4.1,'L2 chọn một chuẩn mỗi người' if flexible else 'L2 chọn ba chuẩn','Ưu tiên tín hiệu rõ trên nhiều kênh\nGiảm độ giống giữa các chuẩn',green,'#E1F3EF')
box(8.58,3.51,4.02,'Khóa tệp phiên','Lưu đặc trưng và trọng số theo cặp\nGhi nhận mọi lượt đã dùng đăng ký')
arrow(3.76,4.15,4.06,4.15)
arrow(8.23,4.15,8.54,4.15)
ax.text(.38,2.91,'02    NHẬN DIỆN',weight='bold',color=green)
box(.4,1.27,3.35,'Một lượt mới','Kiểm tra phiên, thời gian và ID\nTrừ nền riêng của từng kênh')
box(4.1,1.27,4.1,'J3 lấy trung vị từng đoạn','55 đoạn × 5 kênh = 275 đặc trưng\nChuẩn hóa bằng tham số đã lưu')
box(8.58,1.27,4.02,'So từng cặp và bỏ phiếu',('K người → K(K−1)/2 cặp' if flexible else 'A/B, A/C, B/C → người thắng')+'\nTrả thêm điểm từng cặp và cờ yếu',green,'#E1F3EF')
arrow(3.76,1.91,4.06,1.91)
arrow(8.23,1.91,8.54,1.91)
arrow(10.59,3.46,10.59,2.61)
ax.text(.4,.56,'SO_DOAN = 55',fontsize=12,weight='bold',color=orange)
location='dòng đầu run.py' if '--single' in sys.argv else 'CAU_HINH.json'
ax.text(2.33,.56,f'Đổi trong {location} trước khi đăng ký. L2 luôn dùng 12 đoạn riêng để đo chất lượng.',fontsize=10.5,color=gray)
fig.savefig(OUT/'kien_truc.png',dpi=112)
plt.close(fig)

data=read(HAND/'results/scores.json')
fig,axes=plt.subplots(2,1,figsize=(12,6.2),sharex=True)
fig.subplots_adjust(left=.08,right=.965,top=.79,bottom=.16,hspace=.34)
fig.text(.052,.93,'115 cách chia 120 giây tiếp xúc',fontsize=19,weight='bold')
fig.text(.052,.866,'Mỗi điểm là một cấu hình. Dữ liệu gồm 23 lượt đo trong ba buổi. Hai biểu đồ dùng hai tập so sánh khác nhau.',color=gray)
x=np.arange(6,121)
for i,(key,title) in enumerate([('L2','Số đúng trên 10 lượt thử sau khi L2 chọn chuẩn'),('live','Số đúng trên 61 trường hợp thay chuẩn đúng thứ tự đo')]):
    ax=axes[i]
    y=np.array([data[str(k)][key] for k in x])
    ax.grid(axis='y',color='#DDE6ED')
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.axvline(55,color=orange,alpha=.5,lw=1.2,ls='--')
    ax.scatter(x,y,s=23,c=np.where(y==max(y),green,'#87A3B8'))
    for k in (6,55):
        ax.scatter(k,y[k-6],s=65,color=orange if k==55 else navy,zorder=4)
        ax.annotate(str(k)+' đoạn',(k,y[k-6]),xytext=(5,9),textcoords='offset points',weight='bold',color=orange if k==55 else navy,fontsize=10)
    ax.set(xlim=(4,122),ylim=(min(y)-.55,max(y)+(max(y)-min(y))*.32+.27))
    ax.set_yticks([6,7,8] if i==0 else [17,19,21,22,24])
    ax.set_title(title,loc='left',fontsize=12,weight='bold',color=navy)
    ax.tick_params(length=0,pad=6)
axes[1].set_xticks([6,15,25,35,45,55,65,75,85,95,105,115,120])
axes[1].set_xlabel('Số đoạn của J3',labelpad=8)
fig.savefig(OUT/'thu_115_ban.png',dpi=112)
plt.close(fig)
