"""Plot actual predicted identities, grouped by day and true identity."""
import os
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
out = ROOT/'runtime/shape_dec'
os.environ.setdefault('MPLCONFIGDIR', str(out/'mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

data = json.loads((out/'adaptive_results.json').read_text(encoding='utf8'))
rows = [(day, r) for day, rec in data['records'].items()
        for seq in rec.values() for r in seq if r['live']]
models = ['Gallery', 'V4', 'Proto', 'Multi', 'Siam', 'Fusion', 'D', 'E', 'F', 'G']
assert len(rows) == 13
fig, ax = plt.subplots(figsize=(12, 7.7))
fig.subplots_adjust(left=.02, right=.99, bottom=.03, top=.97)
ax.set(xlim=(-2.6, 10.3), ylim=(15.8, -3.2))
ax.axis('off')
ink = '#182f48'
def label(x, y, text, size=11, align='center', weight='normal', color=ink):
    ax.text(x, y, text, va='center', ha=align, fontsize=size, fontweight=weight, color=color)
label(-2.4, -2.55, 'Ai được nhận diện đúng sau khi đăng ký?', 19, 'left', 'bold')
label(-2.4, -1.55, 'Mỗi ô ghi người model dự đoán.  Xanh = đúng,  cam = sai.     D = Dương, P = Phúc, T = Tài.', 11, 'left')
label(-2.32, -.52, 'Ngày', 10, 'left', 'bold')
label(-1.33, -.52, 'Mẫu thật', 10, 'left', 'bold')
for j, m in enumerate(models):
    label(j+.5, -.52, m, 10, weight='bold')
    label(j+.5, 13.65, str(sum(r['pred'][m] == r['truth'] for _,r in rows))+'/13', 11, weight='bold')
for i, (day, r) in enumerate(rows):
    if not i or day != rows[i-1][0]:
        label(-2.32, i+.5, day.zfill(2)+'/12', 10, 'left', 'bold')
        ax.plot([-2.32, 10], [i,i], lw=1, color='#72859a')
    label(-1.33, i+.5, r['query'][:-1]+' '+r['query'][-1], 10, 'left')
    for j, m in enumerate(models):
        correct = r['pred'][m] == r['truth']
        ax.add_patch(Rectangle((j+.017, i+.027), .966, .946, linewidth=0,
                               facecolor='#cbede2' if correct else '#ffebdf'))
        label(j+.5, i+.5, r['pred'][m][0], 11, weight='bold' if correct else 'normal',
              color='#075c4c' if correct else '#904017')
ax.plot([6,6],[-.9,14],color=ink,lw=1.4)
label(-2.32, 13.65, 'Số lượt đúng', 11, 'left', 'bold')
label(-2.32, 14.95, 'Bên phải vạch đậm là bốn kiến trúc mới. Mỗi ngày dùng mẫu đầu tiên của từng người làm chuẩn.', 10, 'left')
fig.savefig(ROOT/'docs/one_shot_20261220_predictions.png', dpi=160, facecolor='white')
plt.close(fig)
