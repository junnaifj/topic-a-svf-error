# P5 重采样中文教程 / Resampling tutorial

> **Later-stage note (2026).** This tutorial records the P5 resampling stage only. SVF, shade and the held-out upgrade test were completed afterwards; see the repository `README.md`, `docs/svf_methods.md` and `tables/`. Statements below that SVF had not yet been calculated describe that earlier stage.

## 0 Overview

日期：2026-10-26。中文为主，关键术语保留 English。

本教程对应 notebooks/01_dem_resample_compare.ipynb 的 Section 1–15，并给出下一阶段 task-by-task 操作。已完成计算、刚补做的可行性预检查、尚未执行的 SVF 方案分别标明。下面代码块是教学／下一步示例，不会因为阅读本教程而自动执行或生成文件。



**研究问题 Research question：** 同一个 Mong Kok core（核心区）的 0.5 m DSM，在共同原点下聚合成 1、5、30 m 后，高程表达和固定位置的取值怎样变化？

本实验只改变 **resolution / spatial support（分辨率／空间支持）**。它不计算 SVF，不模拟新的 LiDAR 测量误差，不代表建筑 LoD 实验，也不把 0.5 m DSM 当作独立 ground truth（真值）。

依次运行所有 code cells（代码单元）；每一步的解释和输出都保留在本 notebook。原始／已处理栅格只读，不输出或覆盖 TIFF，不生成外部图片。Git 只提交本 notebook。

**更新 v2：用户选定 A 组 15 点（低表面／屋顶内部／高差边界各 5）及 B 组 15 点（相对开阔／窄街／两侧高度差明显各 5）。这是分层目的性诊断，不是总体随机样本或独立实测 validation。**

**执行记录：** 下方结果由项目 `.venv/bin/python` 按单元顺序实际执行并嵌入；本次不依赖 Jupyter kernel。未来在 JupyterLab 中请使用具有这些依赖的 Python kernel，并执行 Restart Kernel → Run All。

阅读约定：下列保留的“仅提交 notebook”等句子描述原 P5 实验的历史交付；本次整理提交 notebook 与本教程。实际分析仍在 notebook 中执行，教程内代码示例均不是新增已运行的 SVF 实验。

核心区实际尺寸为 501.5 × 499 m，面积 250,248.5 m²，约 0.25 km²；不是 0.5 km²。

### 基础术语与输入／输出
| 名词 | 基础解释 | 本项目取值／用途 |
|---|---|---|
| DSM | 每个 XY 的上表面高程；地面、屋顶、树冠均可能出现 | CEDD 2020、0.5 m |
| DTM / DEM | 这里指地面高程表达 | 参考地面来源候选；不能自动证明人行道台阶高程 |
| nDSM | DSM−DTM，相对地面的表面高度 | 辅助选点；不是自动完成建筑／植被分类 |
| CRS | 坐标参考系统，规定 XY 如何对应真实位置 | EPSG:2326，横向单位 m |
| vertical datum | 高程的零面／基准 | 不等于横向 EPSG:2326；须另外核对 HKPD 等产品元数据 |
| transform | 像元行列与坐标的对应 | 规定原点、像元宽度、行方向 |
| origin | 网格起算位置 | P5 左上角 (835257.5, 820282.5) |
| resolution | 像元边长，不是测量 accuracy | 0.5、1、5、30 m |
| extent / bounds | 整幅栅格的地理范围 | west,south,east,north |
| spatial support | 一个值代表的空间区域 | 完整 30 m 块代表 900 m² 的平均；边缘块可能只有部分支持 |
| NoData | 没有可用观测，不是零高程 | 原标记 −9999；计算中转成 NaN |
| QA | Quality Assurance，质量保证／检查 | 网格一致、缺测、算术、范围和输入不变检查 |
| input field / index | 输入数据字段，或算法索引 | 如 x,y、DSM、row,col、FeatureType |
| target / outcome metric | 希望计算或比较的结果 | P5 的 Δz、RMSE_z；下一阶段的 SVF、ΔSVF |
| limitation | 哪些证据或模型范围不足以支持更强结论 | 写清“结果适用于什么、不支持什么”，不是泛泛说数据不好 |

数据与官方来源：
- 本地栅格：项目 data/processed/ 下的 core/acq/mosaic DSM、DTM。
- [CEDD 2020 LiDAR 元数据](https://ginfo.cedd.gov.hk/geoopendata/Data/LiDAR/2020%20LiDAR.xml)：用于追踪产品调查、坐标与基准信息；每个产品处理说明仍需核对。
- [LandsD 3D Pedestrian Network](https://portal.csdi.gov.hk/csdi-webpage/dataset/landsd_rcd_1637222018065_52265)：网络位置／属性。
- [LandsD Building](https://portal.csdi.gov.hk/csdi-webpage/dataset/landsd_rcd_1637211194312_35158)：建筑 footprint／类型；并非独立的 2020 真值。
- [Open3Dhk](https://3d.map.gov.hk/) 与 [LandsD 官方功能说明](https://www.landsd.gov.hk/en/survey-mapping/mapping/3d-mapping.html)：Streetscape 360、当前街景与空间上下文；需逐点查看是否有覆盖及采集日期。
- [香港测绘处高度转换说明](https://www.geodetic.gov.hk/en/gi/height_transf.htm)：GNSS 椭球高与本地 HKPD 高度不能直接混用。这里不提供一个常数改正来替代正式转换。

## 1 What each notebook section does

本节按 notebook Section 编号导航。保留原方法说明与补充逐步讲解；英文 notebook 只保留执行、审计与研究日志所需内容。

以下“代码”均已位于原 notebook 中；本节解释其输入、算法和含义，而非另起一个不同实现。

#### P5-01 / Section 1：定位输入、冻结实验

| 项目 | 说明 |
|---|---|
| 方法／函数／工具 | Python pathlib 找 ROOT；hashlib.sha256() 给文件生成内容指纹；platform、包的 __version__ 记录环境 |
| 输入 | config/study_area.json 的存在标识、core DSM 文件、TARGET_RESOLUTIONS=(1,5,30) |
| 操作顺序 | 在仓库或 notebooks 中运行 → 找到 ROOT → 指定相对输入 → 记录 SHA256 与版本 |
| target／读法 | 有且只有预期数据路径；hash 用于判断文件是否变过，不是高程误差指标 |
| pros / cons | 路径可迁移、可追踪；hash 相同不表示数据准确，只表示字节相同 |

首次打印的 Experiment 字符串仍保留旧 v1 标签；该 notebook 的 A/B 实验身份应以 Section 14 的 P5_core_blockmean_AB15_v2 为准。此显示标签不改变数值。

#### P5-02 / Section 2：读取 DSM 与只读 QA

| 项目 | 说明 |
|---|---|
| 方法／函数／工具 | rasterio.open()；read(masked=True)；numpy.isfinite()；assert |
| required inputs | CRS、transform、shape、dtype、NoData、栅格数值 |
| 操作 | 确认单波段、EPSG:2326、a=+0.5/e=−0.5、无旋转；将缺测转 NaN；统计范围 |
| targets／标准 | shape=998×1003；NoData=−9999、core 缺测率 0%；mean≈25.551 m、min≈3.426/max≈260.316 m |
| 结果怎么读 | e<0 是数组向下行进时 Northing 变小，不是“高程向下”；dtype float32 是存储精度类型，不是测量精度 |
| pros / cons | 在计算前发现位置／单位／缺测错误；不能替代现场或产品精度验证 |

北向上网格的简化变换：
\[
x_c=x_0+(c+1/2)r,\quad y_r=y_0-(r_{\rm row}+1/2)r.
\]
c、\(r_{\rm row}\) 是从 0 起的列／行号，r 是像元边长。注意行号和分辨率不是同一个变量。

#### P5-03 / Section 3：整数分块平均与算术测试

| 项目 | 说明 |
|---|---|
| 方法／函数／工具 | block_mean()；numpy.full、reshape、isfinite、nansum、divide；Affine.scale |
| inputs | z、源 transform、目标 r；三个目标分别直接读取同一 z |
| algorithm | k=r/0.5 → 东南补 NaN → reshape 成“块行、块内行、块列、块内列” → 对块内两个轴求 sum/count |
| targets | 块均值、有效源像元数 count、support fraction、真实 transform；共同原点 |
| 标准 | k 必须是正整数；总有效源像元数守恒；加权总和守恒；均值不超出源 min/max |
| pros / cons | 规则透明、面积均值可解释；牺牲局部形状与峰值，部分边缘块需单独解释 |

\[
I_i=\begin{cases}1&\text{有效}\\0&\text{缺测或 core 外}\end{cases},\quad
n_B=\sum I_i,\quad \bar z_B=\frac{\sum I_i z_i}{n_B},\quad f_B=\frac{n_B}{k^2}.
\]
n_B=0 的块继续缺测，不能除以零。完整块中每个 0.5 m 像元面积相同，故每个有效像元等权。f_B 无单位，1 表示完整支持；0.4539 表示约 45.39% 支持，不是 45.39% 测量 accuracy。

例如 2、2、10、10 的平均为 6 m；最大值算子会给 10 m。选择 block mean 是在研究一种明确的 representation simplification，不是在声称它是所有应用的最佳下采样。

测试用 4×4 人工数组得出预先知道的均值，并测试 NaN 边缘。这是 implementation verification（实现检验）；不能称为现实数据 validation。

#### P5-04 / Section 4：汇总各尺度

| r | k | shape 行×列 | full blocks | partial blocks | min/max (m) |
|---|---:|---:|---:|---:|---|
| 0.5 | 1 | 998×1003 | 1,000,994 | 0 | 3.426 / 260.316 |
| 1 | 2 | 499×502 | 249,999 | 499 | 3.485 / 259.515 |
| 5 | 10 | 100×101 | 9,900 | 200 | 3.582 / 256.935 |
| 30 | 60 | 17×17 | 256 | 33 | 5.740 / 131.590 |

\[
\bar z_{\rm weighted}=\frac{\sum_B n_B\bar z_B}{\sum_B n_B}.
\]
所有尺度约为 25.551387 m，是由分块守恒预期得到的结果，并不证明城市几何细节没损失。

cell_std 是 numpy.nanstd() 的 ddof=0 输出：
\[
\sigma_{\rm cells}=\sqrt{M^{-1}\sum_B(\bar z_B-\bar z_{\rm cells})^2}.
\]
它衡量输出像元值的离散程度；这里不是随机高程噪声 σ、也不是仪器 accuracy。边缘块与完整块支持不同，未加权的 cell_std 需谨慎跨尺度解读。

操作：先读 shape／bounds，再读 full/partial，再看 range／weighted mean；不要只比较最高值。
Pros：检查几何和总体守恒。Cons：全局统计可掩盖局部街道失真。

#### P5-05 / Section 5：选择外部数据

| 方法／工具 | 输入 | 为什么选 | 需要得到什么 | 限制 |
|---|---|---|---|---|
| 官方属性审查 | 行人网络 schema 和路线 XYZ | 与行人位置较匹配，能区分路线类型／遮盖等 | 带 route ID 的候选位置依据 | 官方 field checking 不等于我们逐点实地核查 |
| footprint 支撑语义 | Building polygons 与 Tower/Podium 类型 | 高 DSM 不一定是屋顶，需另一个语义层 | 建筑 label 和周边几何 proxy | 当前图层与 2020 DSM 有时间差，且可能同源 |

原始链接见第 1 节及 notebook Section 5。Pros：选择依据可审计；Cons：不同数据并不自动等于独立数据。

#### P5-06 / Section 6：冻结下载响应及检查完整性

| 项目 | 说明 |
|---|---|
| 函数 | make_query_url()、fetch_current()、decode_snapshot()；urllib、json、gzip、base64、SHA256 |
| input fields | query envelope、inSR/outSR=2326、outFields、returnGeometry/returnZ；响应 features 与字段 domain |
| 操作 | 验证 JSON／error／exceededTransferLimit → 核对 CRS → 保留完整快照及 hash |
| targets | 2,725 条网络记录、1,029 条建筑记录；默认离线使用冻结快照 |
| 解读标准 | feature 数量与是否截断是下载 QA；不是地物完整度或位置 accuracy |
| pros / cons | 避免线上更新影响结果；压缩快照较难手工阅读，但 decode 后可检查 |

base64 是编码、gzip 是无损压缩，不是地理分析算法。fetch_current() 不会自动替换冻结输入；未来更新应另建实验版本。记录的修订日期不等于实地采集日期。

#### P5-07 / Section 7，第一部分：几何转换、nDSM 与建筑栅格化

| 方法／函数 | input | algorithm／target | 阅读方式 |
|---|---|---|---|
| esri_polygon() | ESRI rings | 按环方向区分外环／孔洞；孔洞归属；转 MultiPolygon | 孔洞不能被误填成建筑 |
| rasterio.features.rasterize() | polygons、shape、transform | 默认 all_touched=False，通常以像元中心判定标签；矢量变为与 DSM 同网格的整数 label | 0=没有标签，正整数=某 feature，不是高度 |
| draw priority | BuildingBlockType | Podium 先，Tower 后，后画覆盖前画 | 防止重叠塔楼高值被裙楼标签吞掉；不是多层重建 |
| numpy.percentile(...,90) | label 内有效非负 DSM−DTM | 得到该 label 的 p90 高度 proxy | 不是实测立面高，也不是所有屋顶的最高点 |

环的有符号面积：
\[
A_s=\tfrac12\sum_i(x_i y_{i+1}-x_{i+1}y_i).
\]
在此 ESRI 数据约定下顺时针外环为负；代码通过方向及包含关系组织孔洞。方向本身不影响真实高程，它是 geometry representation 的规则。

\[
nDSM(x)=DSM(x)-DTM(x),\qquad H_{\rm proxy}(b)=Q_{0.9}\{nDSM_i:i\in b,\ nDSM_i\ge0\}.
\]
非负筛选仅用于这个 proxy 的统计，不是修改原 DSM/DTM。numpy 默认线性分位数插值给出排序位置之间的数值；p90 不是“90% 信心的建筑高度”。

Pros：能关联高程与建筑语义、减少某些极值影响。Cons：设备／树冠／podium、栅格化边界、时间错位和 acquisition 裁切都可能影响 proxy。

#### P5-07 第二部分：A 组候选生成与空间分散选样

| 类别 | inputs／公式 | 操作与结果 | 解读及 pros / cons |
|---|---|---|---|
| low | 7×7 源像元窗口，nDSM −0.3～1 m，DSM range≤1 m，窗口无建筑 | 2 m 步长扫描，满足者进入 pool；选 5 点 | 选择稳定低表面；不等于已证实的人行道 |
| roof | Tower label、11×11 窗口同 label、range≤2 m、中心 nDSM≥10 m | 选 5 个不同 footprint 的内部点 | 有利于观察屋顶平均效应；偏好平坦大屋顶，不代表全部屋顶 |
| edge | 11×11 同时有建筑/非建筑、nDSM min≤1/max≥10、DSM range≥10 m | 选 5 点 | 检验边界混合；点属于边界邻域，未必在真实立面线上 |

\[
Range_W(p)=\max_{i\in W(p)}z_i-\min_{i\in W(p)}z_i.
\]
7×7 支持 3.5×3.5 m，11×11 支持 5.5×5.5 m。局部窗口使用 sliding_window_view；numpy.pad(mode='edge') 复制数组最外层用于窗口定义，这与 block_mean 的 NaN 补块是两件事。选点离边界至少 10 m，大于窗口半径，因此这些候选不依赖复制边缘。

当前候选池：low=6,169、roof=529、edge=12,882。数量表示规则匹配，不是分类正确率。

choose_spread() 的距离：
\[
d(p,q)=\sqrt{(x_p-x_q)^2+(y_p-y_q)^2}.
\]
先取接近候选池中心的点，再贪心最大化距已选点的最小距离；候选顺序固定，类间也执行同组≥30 m。roof 同时要求不同 label。没有随机抽样，所以没有必要捏造 seed。

Pros：分散、可重现、不按 Δz 挑样本。Cons：目的性、非概率、对规则／类别顺序敏感；30 m 间距不能保证统计独立。

#### P5-07 第三部分：B 组路径取样、桌面筛选与形态分层

| 子任务 | 计算／函数 | inputs → targets | 阅读标准 |
|---|---|---|---|
| 属性过滤 | if 条件＋schema domain | Outdoor、Footway、NonCovered、Enabled、Certain；无 FloorID/AccessTimeID → 1,392 条路线 | 缺少访问时间记录不证明 24h 开放 |
| 沿线生成候选 | norm、cumsum、searchsorted、线性内插 | 路线 XYZ；从 5 m 起每 10 m，避开最后约 2 m → 907 个位置 | 这里沿线路径内插，不是 DSM 插值 |
| 几何兼容筛选 | rowcol()、av() | core 内、无建筑覆盖、nDSM −0.3～1 m、abs(routeZ−DTM)≤1 m | 1 m 是筛选容差，不是已知 accuracy |
| 双侧近似立面 | ray() | 法线两侧，0.5 m 步进，最多 50 m，Tower/Podium 且 proxy≥3 m | 不是完整三维 ray-tracing，也不是 SVF |
| full support | 行列号<960 | 排除 7 个落入 30 m partial blocks 的候选 → 195 个候选 | 只限制点集，不裁掉展示 core |

沿一条线段：
\[
L_j=\|P_{j+1}^{XY}-P_j^{XY}\|,\quad
t=(s-C_j)/L_j,\quad P(s)=P_j+t(P_{j+1}-P_j).
\]
s 是沿线 chainage（距离），C_j 是累计距离；XYZ 在当前线段上内插。垂直高程内插不证明 routeZ 与 DTM 基准独立一致。

切向单位向量 \((d_x,d_y)\) 的左法线为 \((-d_y,d_x)\)。两侧 first hit 得到：
\[
W_{\rm gap}=d_L+d_R,\quad H_{\rm proxy}=(H_L+H_R)/2,\quad AR_{\rm proxy}=H_{\rm proxy}/W_{\rm gap}.
\]
W_gap 是建筑间隙 proxy，不是 sidewalk clear width；H/W 也不是 SVF。后排更高建筑、其他方位和树仍可能遮挡。

| B 类别 | pilot 操作定义 | 当前 pool | 选取 |
|---|---|---:|---:|
| open | W_gap≥20 m 且 AR≤1 | 13 | 5 |
| narrow | W_gap≤15 m 且 AR≥1 | 35 | 5 |
| contrast | 高度差≥20 m 且高度比≥2，且不属于前两类 | 68 | 5 |

规则不是全球标准，也不是给一个点赋 LCZ。形态参数意义可参见 [Stewart and Oke (2012)](https://doi.org/10.1175/BAMS-D-11-00019.1)。5+5+5 是为了 pilot 对照，不代表真实各类出现比例；未分类候选没有强行分进三类。无双侧建筑的公园／广场也可能被该规则排除，因此 open 不覆盖全部开放空间。

Pros：解释性强、贴近网络位置。Cons：proxy 和时间差限制明显；点仍须独立核实。

#### P5-08 / Section 8：逐点核实表不是“全部已实地验证”
date_text() 把 epoch milliseconds 转成可读日期；pyproj.Transformer(always_xy=True) 将 EPSG:2326 XY 转成 WGS84 lon/lat，仅便于定位，不改变分析网格。

输出字段：point_id、XY／经纬度、route ID、street、chainage、官方属性、routeZ／DTM／nDSM、H/W proxy、修订日期、LevelSource、核实状态。

读取时分开：
- network_and_raster_checked：已有资料的交叉检查已做。
- imagery_status= pending：还没逐点用独立影像确认。
- field_status= pending：没有亲自现场测量。
- temporal_match_2020= pending：没有证明当前网络与 2020 完全对应。

Pros：防止证据混淆。Cons：表格填写完整不等于每项已验证；证据状态必须如实记录。

#### P5-09 / Section 9：固定坐标取值与分组指标
对北向上网格，包含点的像元通常为：
\[
c=\lfloor(x-x_0)/r\rfloor,\quad i=\lfloor(y_0-y)/r\rfloor.
\]
使用 rowcol() 完成；边界采用对应网格的行列规则，不再额外 bilinear 平滑。

\[
\Delta z_{p,r}=z_r(p)-z_0(p),\quad
Bias=\frac1n\sum e_p,\quad MAE=\frac1n\sum |e_p|,\quad RMSE=\sqrt{\frac1n\sum e_p^2}.
\]

| 指标 | 读法 | 陷阱 |
|---|---|---|
| bias | 正：整体偏高；负：整体偏低 | 正负可能抵消 |
| MAE | 平均差异幅度，保留 m 单位 | 不告诉方向 |
| RMSE | 对大差更敏感的幅度指标 | 不是“±精度”，也不是最大误差 |
| median absolute | 一半样本的绝对差不大于它 | 小样本不稳定 |
| max absolute | 最严重个例，需定位核查 | 不能只因极端就删点 |
| unique cells | 有多少不同的粗像元预测 | 不同点不一定是独立样本 |

原 notebook 已包含 30×4=120 条记录与每组／子类统计；所有检查点支持比例均为 1。

| resolution | A-all bias / RMSE (m) | B-all bias / RMSE (m) |
|---|---|---|
| 1 m | −0.336 / 0.898 | +1.843 / 4.351 |
| 5 m | +0.962 / 4.121 | +15.055 / 31.234 |
| 30 m | −1.779 / 32.472 | +21.965 / 34.515 |

A-all 在 30 m 的 bias 接近零但 MAE≈24.274 m，正是“不能只看均值”的例子。A/B 位置和场景组成不同；A-all vs B-all 不是因果实验。Pros：把局部变化量化；Cons：n=5/15、选样偏好、空间相关，不能推总体结论。

#### P5-10 / Section 10：六张图分别在回答什么
| 图 | 函数／设置 | 先看什么 | 与谁对比／不能推出什么 |
|---|---|---|---|
| 四幅 DSM | imshow、Normalize、共同 extent、nearest 显示 | 色标是高程 m；街道／边界／高值峰 | 同一坐标跨尺度；不是 SVF 图 |
| A/B 定位 | scatter、annotate、网络叠加 | 各点位置、类别、空间分布 | 不能由网络线判断现场无障碍 |
| A 的15小图 | acquisition DSM＋footprint | 是否符合低表面／屋顶／边界邻域 | 不是独立影像真值 |
| B 的15小图 | 同上＋法线 first-hit 线 | 是否有明显几何错位、proxy 是否合理 | 线段不是实测宽度 |
| A/B 曲线 | 同 y 轴、log x 轴、细线点、粗线均值 | 正负、非单调、个例 | log 轴不是时间，不能解释为变化速率 |
| 交叉指标图 | bias/MAE/RMSE 并列 | 均值抵消及大差影响 | 不是组间显著性检验 |

nearest 在这里仅是图形渲染方式，不是本次 block-mean 算法。局部小图读 acquisition 外围上下文，但这些外围值没有进入本次 core block mean。

Pros：定位机制；Cons：统一全高程色标可能让低处细节不明显，图片也不能替代数值。

#### P5-11 / Section 11：重建回源支持比较
numpy.repeat() 把每个粗均值复制到它覆盖的源网格位置，再裁回 core：
\[
\hat z_r(x_i)=\bar z_{B_r(i)},\qquad e_i=\hat z_r(x_i)-z_0(x_i).
\]
这只是把“哪个空间区域用哪个均值代表”展开，不是恢复真实细节，也不是再生成一份独立测量。

整个 core 的 bias≈0，是分块平均守恒的数学结果；RMSE 从 4.979→10.875→24.347 m，说明局部表达差异增长。它与 A/B 样本 RMSE 使用不同位置集合／支持，不能混成同一个指标。
Pros：避免只看30点；Cons：仍以原 DSM 为参考，不验证现实。

#### P5-12 / Section 12：边缘、完整矩形与显示窗口
原 core 501.5×499 m；整块网格的尺寸由 ceil 决定。30 m 需要 17×17＝510×510 m。
东侧多 8.5 m，南侧多 11 m；并没有从 mosaic 读入这些区域的新观测。

东南角实际支持是 21.5×19 m，原像元数 \(43×38=1634\)，\(f=1634/3600≈0.4539\)。支持内平均可计算，但不能当成完整 900 m² 的真实平均。
matplotlib xlim/ylim 只隐藏 core 外部分；数据 transform 和 shape 没变。

A/B 所有点另外限制在共同完整支持内部，排除这些边缘块；整幅 P5 图仍保留原 core。
Pros：不伪造外部观测；Cons：边缘值不能直接作为下一步完整遮挡输入。

#### P5-13 / Section 13：Findings 与机制解释
先报告“在哪里、多少、相对什么”，再提出机制，最后说明证据不足。
例如：30 m 屋顶候选点均值降低，与混合周边较低表面一致；仍需排除 footprint 时间错位、屋顶设备和局部分类问题。不能直接写“因此 SVF 一定高估”。

#### P5-14 / Section 14：复现与实现检验
| 检查 | 方法 | 成功表示什么 | 不表示什么 |
|---|---|---|---|
| 输入未变 | SHA256 前后／冻结值一致 | 没改源文件 | 数据无误 |
| 120 个取值 | rasterio.sample() 独立查询 reference；直接源数组切块均值核对 | 行列取值与聚合实现一致 | 现实位置验证 |
| 网格／支持 | assert transform、shape、full support | 比较没有无意移动网格 | 算子适合所有任务 |
| 版本／参数 | record 字典 | 能追踪这一次实验 | 不同版本一定等价 |

Pros：可审计；Cons：verification（实现正确）和 validation（现实有效）必须区分。

#### P5-15 / Section 15：Interpretation log 不是额外模型
逐条写 Observation → Possible mechanism → Alternative explanation → Evidence status → Limitation → Next test。
这是科研推理记录，不是要把所有结果解释成预先期待的故事。现在即可开始写；独立证据不足的地方写 pending，不必等待全部不确定性消失。

### 原 Section 1 的完整说明

在仓库根目录或 notebooks/ 启动，所有路径相对 ROOT。1、5、30 m 均直接从 0.5 m core 聚合，保持左上角原点。本版用完整可重现的选择算法生成 A/B 点，替代上一版 9 个规则演示点。需要 core DSM/DTM 与 acquisition DSM/DTM 四个本地栅格；仅只读，不生成 TIFF 或外部缓存。

代码按顺序运行；输入快照、选点、清理、计算、图表、验收与解释均在本文件。没有安装 JupyterLab 的环境也可以按顺序执行 code cells；已嵌入的输出可先阅读。

### 原 Section 2 的完整说明

DSM（Digital Surface Model，数字表面模型）每个像元存储地表／屋顶／树冠等最上层表面的高程，单位 m；不是建筑净高度，也不是 SVF。`NoData` 是缺测标记，不是 0 m。

检查 CRS、像元尺寸、north-up（北向上）、NoData、有效数据量和真实边界。这里使用已对齐到原始像元的 **实际 core**，其尺寸可以略大于规划 bbox。

### 原 Section 3 的完整说明

目标像元边长为 $r$ m，原始边长 $r_0=0.5$ m，分块系数 $k=r/r_0$。每个完整 block 包含 $k^2$ 个原始像元；1、5、30 m 分别对应 2×2、10×10、60×60。

$$\bar z_B=\frac{\sum_{i\in B} I_i z_i}{\sum_{i\in B}I_i},\quad
 f_B=\frac{\sum_{i\in B}I_i}{k^2}$$

$I_i=1$ 表示有效原始像元，缺测为 0。$f_B$ 是 **valid-support fraction（有效支持比例）**：既反映 core 边缘不足整块，也反映块内缺测；没有缺测时才等于几何 coverage。每个有效像元等权，源网格等面积，所以这是面积平均（area mean）。

**共同原点 shared origin：** 所有网格固定原始 core 左上角，向东／向南划块。1、5、30 m 的像元边界彼此嵌套，并都与 0.5 m 源网格对齐；共同原点不意味着各尺度的像元中心相同。

**边缘 policy：** 只在东侧／南侧补 NaN 以完成数组形状，计算时排除 NaN；不增加外部城市数据，不用 0 m 补边。外圈像元仍有规定的 1/5/30 m footprint（足迹），但平均值可能只代表 core 内的一部分。记录这些 partial blocks，解释时重点看完整块。未来 SVF 必须从更大的遮挡环境重新生成输入，不能把这个孤立 core 当完整环境。

使用 float64 运算，避免把平均值截断成整数。此处不用 bilinear/cubic interpolation（双线性／三次插值），也不使用 Kriging/IDW。

### 原 Section 4 的完整说明

`partial` 是有值但支持比例小于 1 的块数。`weighted_mean` 以每块有效源像元数加权，因此应等于源 DSM 均值；直接平均粗像元，会让边缘小块得到过多权重。`cell_std` 是各有效输出像元平均值的标准差，不是测量精度或不确定性。最小／最大值收缩是平均的预期现象，不能直接解释为数据更准确。

以下完整矩形 bounds 可能向东／向南超出原 core；那部分没有引入新观测。图的显示窗口仍固定为原 core。

### 原 Section 5 的完整说明

**研究对象与数据匹配：** 本研究后续关注 pedestrian SVF，观察位置应尽量对应可步行的室外地面。车行道路中心线不能直接代表人行道；只凭 DSM 低值也不能证明可步行。LandsD 的 3D Pedestrian Network 提供带 XYZ 的路线，以及室内／室外、路线类型、遮盖、启用、通行时间关联、位置确定性等属性，因此可审计地排除明显不适合 DSM 行人分析的天桥、隧道、室内、有盖路线等。

**官方解释：** CSDI 描述该网络来源于多种资料及 field checking；这表示提供方的方法，不表示本研究亲自逐点实地核实。数据目录列出的季度更新不是每条路线当前准确性的保证。

**另外使用 Building footprint：** 官方 Building 数据提供建筑／构筑物多边形与类型；用来支撑 A 组屋顶候选的语义，以及 B 组周围立面间距的 proxy。它不是独立的 2020 年建筑真值；当前图层与 2020 DSM 不一致处必须记录并排除不兼容位置。

| 来源 | Harvard citation / 原始链接 | 在本研究中的 contribution |
|---|---|---|
| 官方行人网络 | Lands Department (n.d.) *3D Pedestrian Network*. CSDI Portal. Accessed 26 October 2026. [Dataset](https://portal.csdi.gov.hk/csdi-webpage/dataset/landsd_rcd_1637222018065_52265); [catalogue](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-3d-pedestrian-network/resource/4c6ec0c5-ec45-43b6-93f0-986492ca45fb) | 提供 pedestrian sampling frame 与带来源的 route ID／属性 |
| 官方建筑 | Lands Department (n.d.) *Building*. CSDI Portal. Accessed 26 October 2026. [Dataset](https://portal.csdi.gov.hk/csdi-webpage/dataset/landsd_rcd_1637211194312_35158) | 建筑 footprint、Tower/Podium 等类型；支撑几何核查 |
| 形态定义 | Stewart, I.D. and Oke, T.R. (2012) ‘Local Climate Zones for Urban Temperature Studies’, *Bulletin of the American Meteorological Society*, 93(12), pp. 1879–1900. [doi:10.1175/BAMS-D-11-00019.1](https://doi.org/10.1175/BAMS-D-11-00019.1) | 说明高度、间距、高宽比和覆盖比例是有意义的形态描述；LCZ 是区域尺度，不能把一个点命名为正式 LCZ |
| 形态参数释义 | WUDAPT (n.d.) *Appendix G: Datasheets for local climate zones*, Stewart doctoral LCZ sheets. Accessed 26 October 2026. [Original sheets](https://www.wudapt.org/wp-content/uploads/2021/05/Stewart_PhD_2011_LCZ_Sheets.pdf) | 解释 H/W 与高度／间距的关系；其中 3–10、10–25、>25 m 可用于高度的参考标签，不能自动证明当地建筑 LCZ |

**版本与时间：** 本次下载日期 2026-10-26；CEDD 为 2020 产品。网络属性中的 CreationDate／LastAmendmentDate 与建筑 DateStamp 不一定是实地采集日期。路线高程 LevelSource 可能本身来自 CEDD，不能称为独立高程验证。

### 原 Section 6 的完整说明

为满足“只提交 notebook”，下面把查询响应及字段定义以 gzip+base64 存入一个 code cell；这是无损压缩的数据快照，不是加密或额外算法。重跑默认离线使用固定快照，避免在线资料更新改变选点。`decode_snapshot()` 完整还原 JSON，并验证 SHA256。可用 `print(ped_snapshot)` 查看全部记录。

下载代码也保留。`fetch_current()` 只返回内存对象，不覆盖冻结数据；显式调用更新资料后应建立新实验版本，而不是悄悄替换本版输入。查询使用 ArcGIS JSON、明确 outSR=2326；不能假定 GeoJSON 也使用投影米制坐标。

下载验收：HTTP／JSON 错误、服务 error、exceededTransferLimit 都需拒绝。后续选择以固定 route ID 排序，排除重复位置；不按 Δz 大小挑点，不删除“结果不好看”的极端值。

### 原 Section 7 的完整说明

先规定规则再计算差值，防止 outcome-driven selection（按结果选点）。这些阈值属于本 pilot 的操作定义，文献支持参数的意义，而不直接规定这些点位阈值。

**A 组：15 个表面诊断点。** 使用 0.5 m DSM、DTM 与官方建筑 footprint：

- **Low surface 低表面：** 中心 3.5×3.5 m 窗口的 nDSM 全部在 −0.3～1 m，DSM range≤1 m，且窗口没有建筑 footprint。低值允许现有 QA 的小负差；它不是“已核实街道”。
- **Roof interior 屋顶内部：** 官方 Tower footprint 内；中心 5.5×5.5 m 窗口全部属于同一建筑 label，DSM range≤2 m，中心 nDSM≥10 m。5 点来自 5 个不同 footprint。标签是 footprint-supported roof candidate；仍需同年代影像验证，不能把 DSM 平坦表面当作屋顶语义真值。
- **Height edge 高差边界：** 中心 5.5×5.5 m 窗口同时包含建筑／非建筑 footprint，nDSM min≤1 m、max≥10 m，且 DSM range≥10 m。点可以在高侧或低侧，不要求精确落在几何边界线上；它代表边界邻域。
- 候选以 2 m 间隔扫描，距 core 边界≥10 m。每类 5 点用空间分散的 deterministic farthest-point selection（确定性最远点选择），同一组内任意两点至少相距 30 m。若数量不足则报错，不自动放宽阈值。

**B 组：15 个官方网络支撑的室外地面候选。** 先保守筛选：Location=Outdoor、FeatureType=Footway、WeatherProof=NonCovered、Enabled=True、PositionCertainty=Certain，FloorID 与 AccessTimeID 为空。空 AccessTimeID 仅表示没有关联的时间记录，不能证明 24 h 无限制开放；PositionCertainty 的官方释义主要涉及郊野／乡村，不能当精度证书。

沿通过筛选的 polyline 从 chainage=5 m 起每 10 m 生成位置，保留原始 XYZ 插值坐标，不吸附到 DSM 或粗网格。排除中心落入建筑 footprint、nDSM 不在 −0.3～1 m，或 |route Z−DTM|>1 m 的点。**1 m 是兼容性筛选容差，不是已证明的精度标准**；LevelSource 可能非独立，垂直基准未经独立确认，不能将该检查称作校准。

**局部形态 proxy：** 以路线切向的法线两侧，每 0.5 m 搜索至 50 m，找到第一个有 2020 nDSM 高度支持的建筑 footprint。两侧首次命中距离之和定义为 $W_{gap}$，不是人行道净宽，也不是测绘确认的街道宽度。命中 footprint 的 2020 nDSM 第 90 百分位作为 $H_L,H_R$；$H_{proxy}=(H_L+H_R)/2$，$AR_{proxy}=H_{proxy}/W_{gap}$。若一侧找不到有效立面，则保守排除。因此 B 的“开阔”仅指有双侧建筑的相对开阔间距，**不代表所有开敞公园或广场**。

| B 分层，每类 5 点 | 本项目规则 | 理由及解释边界 |
|---|---|---|
| Relatively open 相对开阔 | $W_{gap}≥20$ m 且 $AR_{proxy}≤1$ | 空间间距相对高度较大；不等于已经计算出高 SVF |
| Narrow gap 窄街间距 | $W_{gap}≤15$ m 且 $AR_{proxy}≥1$ | 距离较小且高度不低；不能把 15 m 当全球街道定义 |
| Height contrast 两侧高度差 | $\lvert H_L-H_R\rvert≥20$ m 且 $\max(H_L,H_R)/\min(H_L,H_R)≥2$，并不属于前两类 | 在本地检验不对称高度的情景；不是所有“高度变化”的完整定义 |

辅助高度标签：<3 m 不纳入立面，3–<10 m low、10–25 m mid、>25 m high；只是受到 LCZ 高度区间启发的 side-height labels，不是 LCZ 赋类。当前 footprint 内的 nDSM p90 是 proxy，可能受树冠、屋顶设备、podium、时间错位及图层重叠影响。

**共同控制：** A 与 B 各自点间距≥30 m，B 中 route ID 不重复；A/B 之间若距离很近会另外报告，不能假定独立。30 m 并不能证明空间独立，统计只作描述，不做显著性检验。

**Full-support point rule：** 所有 A/B 点还必须落在每个目标尺度的完整支持块内。对当前嵌套网格，等价于源行列号均 <960；此共同内部区域从原点向东／南各 480 m。只限制检查点，未裁掉原 core 或改变地图范围。筛选仅依据几何和支持量，发生在计算 Δz 之前。

**nDSM 与 footprint overlap 清理：** 此处 nDSM=DSM−DTM，为相对地面的表面高度 proxy，可能包括建筑、树冠或设备。为避免绘制顺序把塔楼高值分配给裙楼，rasterization 明确先画 Podium，再画其他结构，最后画 Tower；同类型按冻结 feature 顺序，后画者覆盖前者。这是确定性的 label 分配规则，不是完整多层几何重建。B 立面搜索仅使用 Tower/Podium，排除 Temporary/Open-sided Structure。每个 label 的 p90 只使用 acquisition 内仍归属它的有效非负 nDSM；仍可能受 podium/tower 几何、屋顶设备或时间错位影响，必须解释为近似指标。

### 原 Section 8 的完整说明

已完成的 desktop verification（桌面核查）：①官方 route 类型／状态／遮盖等属性；②保留 route ID、路径 chainage、网络 XYZ；③与当前 footprint 及 2020 DSM/DTM 的兼容性筛选；④局部形态 proxy 分类；⑤下方定位图与逐点小图检查。

**仍未完成：** 每点的同期／近期街景、正射影像或现场确认，路线 Z 的独立高程基准确认，2020 现状与当前网络的逐点时序匹配。所有 B 点是 desktop-screened candidates，不是 field-verified observations；所有 A 屋顶点也不具有独立语义真值。`LevelSource=CEDD` 等共源证据不能计作 independent validation。

**之后如何核实，逐点记录：**

1. 用下表经纬度／EPSG:2326 坐标定位官方地图及可用街景，确认点落在人行道而非车道；保留图像来源 URL、采集日期、检查日期与截图编号。
2. 检查是否有檐廊、棚架、树冠、天桥、台阶／坡道或多层平台；若存在 DSM 无法表达的下层空间，标记 exclude_from_ground_SVF，给出理由，另编号补点，保留旧记录。
3. 核对网路修订日期和影像采集日期；对于 2020 DSM，优先同期证据。当前影像只能支撑当前可见状态。
4. 现场可行时记录安全可达性、GNSS／地图定位方法与误差、观察高度、朝向、照片编号及天气。无需为 P5 进入屋顶或车道。
5. 用独立证据核对高度／宽度；目前 H/W 是 proxy，不是实测。逐项填写 pass/fail/unknown，不以“官方数据”替代检查。
6. 正式 SVF 使用的 B 点冻结后再算所有情景。若替换点，重新计算所有尺度；禁止只替换结果异常的点。

本 notebook 已逐点预填 network/raster/morphology 证据及 pending 标记；下方表格保留精确坐标，输出不按结果筛选。

### 原 Section 9 的完整说明

每个点使用相同的物理坐标，查询该尺度中包含它的像元；不用 bilinear 插值，不把点移到粗像元中心。A 的点已在源像元中心，B 则保留网络内插位置，两者都执行同一 containing-cell 查询规则。

$$\Delta z_{p,r}=z_r(x_p,y_p)-z_{0.5}(x_p,y_p)$$
$$Bias_r=\frac1n\sum_p\Delta z_{p,r},\qquad MAE_r=\frac1n\sum_p|\Delta z_{p,r}|,\qquad RMSE_r=\sqrt{\frac1n\sum_p\Delta z_{p,r}^2}$$

这里所有单位为 **m**，是 representation differences（表达差异）；不是独立实测 accuracy，也不是 SVF。A/B 各组总体及每个 5 点子类均报告 n、bias、MAE、RMSE、最大绝对差、unique coarse cells。A/B 的点位／类别组成不同，组间指标差异不能单独归因于“行人”或“屋顶”；最有意义的对照是 A-low 与 B，仍有地理和选样混杂。

**空间支持交叉检查：** 同一粗像元里的点不具有独立的粗网格预测。保留点间距、共享 coarse-cell 及 A/B 距离记录，不做 t-test、p-value 或总体推断。本实验没有随机采样，因此不需要伪设一个 random seed；算法是确定性的。

### 原 Section 10 的完整说明

**四幅并排图：** 参考 0.5 m 与 1/5/30 m DSM；相同色标、相同 core 显示范围、nearest 图形显示，避免显示软件再次平滑。对照同一地理位置的边界与高值区域，不能把各图颜色当成独立自动拉伸后的值。

**A/B 定位图：** 类别不同颜色、点 ID 与下表一一对应。B 图叠加通过属性筛选的官方步行网络；底图仍是 2020 DSM，不是独立影像证据。

**逐点小图：** 各点周围 50×50 m 的 reference DSM 和当前 footprint；B 另画法线搜寻线。白点是固定位置，红色线是 footprint；图像是桌面几何检查，不证明现场通行或 2020 网络一致。

**两组变化曲线：** 每条细线代表一个点，粗线表示本组有符号均值。x 轴为像元边长，y 轴为 Δz；正值表示粗像元更高，负值更低。均值接近零也可能由正负抵消造成，必须结合 MAE/RMSE。

**交叉比较图：** A-all、B-all 与各子类指标并列。比较的是不同选样集合的描述性敏感性，不是同地点控制实验，不能称为因果效应。

逐点小图使用 acquisition DSM 补充 core 外的可见上下文，避免靠近 core 边界出现白边；这些外部值只用于定位图，不参与本次 core block mean 或检查点取值。仍不是独立影像验证。

### 原 Section 11 的完整说明

把每个粗像元的常数平均值按其 footprint 展开回原 0.5 m 网格，仅用于在共同支持上比较 $\hat z_r(x)$ 与 $z_0(x)$；这是 piecewise-constant reconstruction（分块常数重建），不是恢复丢失的细节，也不是又一次真实测量。这里的 RMSE 与 15 点样本 RMSE 的分母／空间支持不同，不能混用。

这一步能检验“是否只看几个点导致误解”；不能为点位真实性提供独立验证，也不等价于 SVF 分析。

### 原 Section 12 的完整说明

**聚合算子 aggregation operator：** 它决定一个目标像元怎样代表其覆盖区域。假设一个 1 m block 内四个 0.5 m 高程为 2、2、10、10 m：block mean=6 m，maximum=10 m，nearest 则取所选邻近像元值。6 m 不一定对应真实存在的平面；它表达该区域的面积平均。这会混合屋顶／街道，正是当前要研究的几何简化。P5 固定 block mean，不同时改 maximum 或 bilinear；其他算子将成为后续独立实验。

**边缘 policy：** 它决定边界外没有观测时怎么办。若最后一个块只有 10、20 两个有效值，其他位置在 core 外，正确 valid-only mean=15 m；把未知位置补成 0 再平均会得到错误的 7.5 m。本实验只为数组形状补 NaN，不把它当观测，且保留 count 与支持比例。源 core 没有缺测，因此这里 partial blocks 来自几何边界；未来若有内部缺测，支持比例也会反映缺测，不能都叫几何覆盖。

**为什么 bounds 伸出 core？** 原 core 宽 501.5 m、高 499 m，不能整除 30 m。保持像元严格 30×30 m 和共同原点时，需要 ceil(501.5/30)=17 列、ceil(499/30)=17 行，完整矩形就是 510×510 m。超出的东／南区域没有从 mosaic 读取新值；边缘块仅代表 core 内现有部分。

| 网格 | 完整矩形宽×高 | 向东超出 | 向南超出 | 边缘部分支持块 |
|---|---|---|---|---|
| 0.5 m | 501.5×499 m | 0 | 0 | 0 |
| 1 m | 502×499 m | 0.5 m | 0 | 499 |
| 5 m | 505×500 m | 3.5 m | 1 m | 200 |
| 30 m | 510×510 m | 8.5 m | 11 m | 33 |

30 m 东南角块实际只有 21.5×19 m 的 core 内支持：43×38=1,634 个源像元，相对完整 3,600 个像元，支持比例约 0.4539。该块的值不是整个 30×30 m 范围的完整观测平均。

**图的显示窗口固定 core：** matplotlib xlim/ylim 只把超出部分隐藏，不改变像元、不重新采样、不补回外部观测。这样四幅图展示相同地理范围。先看 summary table 的 bounds／support，再看图，避免将视觉上的相同边框误读为栅格真实 bounds 完全相同。

**以后做 SVF：** 要从现有 mosaic 读取同一完整物理遮挡域，包括 core 外的周围建筑／地形，并以一致域生成各尺度输入；不能把这些 partial core blocks 直接作为完整遮挡环境。分析 core 是结果汇总区，不等于遮挡计算域。

### 原 Section 13 的完整说明

下一个 cell 根据真实计算值输出发现，后面的 interpretation log 留给研究者继续记录。数值结果与机制解释必须分开；不同点的变化不一定单调，不能为了匹配预期删点。

### 原 Section 14 的完整说明

本版完整包含：计算方法选择、原始输入读取和缺测处理、geometry／网络清理与排除规则、A/B 确定性选点代码、冻结外部证据、120 行逐情景取值、两组曲线、交叉比较、四幅并排地图、逐点几何图、结果解释和待核实项目。**没有**偷偷补全 NoData、修高程、删除极端值、运行 SVF 或宣称现场验证完成。

**P5 computational resampling（计算部分）可在下面 QA 通过后视为完成，开始 interpretation log。** B 点的独立影像／现场／2020 时序核实尚未完成，因此不能把 B 当作已验证的正式行人 SVF 样本。Interpretation log 从现在就可以写，未核实项应记录为 limitation，而不是等待所有不确定性消失。

所有 raw/processed 输入只读，SHA256 必须保持不变。只有 notebook 进入本次 commit；不存在额外 TIFF／ZIP／图片文件提交。

### 原 Section 18 的完整说明

下方代码只读取现有 B 点与已算 DSM 高程，检查观察者是否高于局部模型表面。没有运行 UMEP、没有生成 SVF，也没有改变原 P5 点集或数据。高度 1.5 m 仍是教学示例。

## 2 Interpreting the numbers

#### 0.1 你真正研究的是一条链
现实城市 → LiDAR 观测与 DSM 产品 → 重采样后的表面表达 → 遮挡几何与观察者定义 → SVF → 对地点的判断。

当前 P5 只完成前半段的“表面表达变化”，尚未算出后半段的 SVF 差异。0.5 m DSM 是 reference（参考），不是未经误差的 reality（现实真值）。这里也没有建立完整的三维建筑模型；DSM 是每个 XY 只有一个上表面高度的 2.5D height field。

**面积更正：** 当前实际 core 是 501.5×499 m，面积 250,248.5 m²，约 0.25025 km²；“0.5 km² core”不正确。500 m 是近似边长，不是面积。

#### 0.2 RMSE 增大不是“证明现实误差增大”
定义：
\[
e_r(x)=\hat z_r(x)-z_{0.5}(x),\qquad
RMSE_z(r)=\sqrt{\frac{1}{N}\sum_{i=1}^{N}e_r(x_i)^2}.
\]
z 是高程，单位 m；r 是目标像元边长；\(\hat z_r\) 是把粗块平均值按其 footprint 展回 0.5 m 比较网格的分块常数表达。

整个 core 的已算结果：

| 比较 | 点／像元集合 | RMSE_z | 含义 |
|---|---|---:|---|
| 0.5 m vs 自身 | 原始有效像元 | 0 m | 同一数组减自身必为 0，不代表产品没有误差 |
| 1 m vs 0.5 m | 1,000,994 个有效源像元 | 4.979 m | 重采样后，原始精细高低差已有一部分不能保留 |
| 5 m vs 0.5 m | 同一集合 | 10.875 m | 区域平均与局部精细值的差异更大 |
| 30 m vs 0.5 m | 同一集合 | 24.347 m | 局部街道、屋顶、边缘等被大块平均，表达差异明显 |

这不是“误差恰好等于每个像元 24.347 m”，也不是“测量准确度为 ±24.347 m”；RMSE 是平方差平均后开根，较大的差会得到更大影响。24.347 m 也不是 SVF 的误差，因为 SVF 没有 m 单位。

相对现实的误差另需 \(z_{\mathrm{truth}}\)：
\[
z_r-z_{\mathrm{truth}}=(z_r-z_{0.5})+(z_{0.5}-z_{\mathrm{truth}}).
\]
目前第二项未知。第一项增大，不能单独证明两项相加后的误差一定增大；它们可能同向或部分抵消。独立验证就是为了检查第二项及最终模型，而不是反复用同一个 DSM 证明自己准确。

#### 0.3 为什么说有方向性？不能只凭 RMSE 说“系统性”
RMSE 不含正负号，因此仅凭 RMSE 不能判断 positive bias 或 negative bias。

已有分组结果：30 m 下 A-low（5 点）平均 +11.136 m，A-roof（5 点）平均 −39.043 m，B-all（15 个候选步行点）平均 +21.965 m。它们显示本次选样有与场景相关的 conditional bias（条件偏差）。

Block mean 是 deterministic operator（确定性算子）：同一输入和设置给出同一输出，不是本次新增的随机噪声。但是“算法确定性”≠“已经用统计检验证明香港所有街道都有系统偏差”。这批点是 purposefully selected，不是随机总体样本；不能外推成全港规律。

建议使用：“在所选检查点中出现方向性变化，与屋顶／街道混合机制一致”，而不是仅凭 RMSE 写“误差不是随机而是系统性的”。

#### 0.4 人行道升高、屋顶降低的具体意思
假设一个 30 m 粗像元含有 20% 的 5 m 低表面和 80% 的 55 m 屋顶：
\[
\bar z=0.2\times5+0.8\times55=45\ \mathrm m.
\]
同一粗像元的值会同时被用于其中的“街道坐标”和“屋顶坐标”：街道相对精细值变成 +40 m，屋顶变成 −10 m。

**现实街道没有升高，建筑也没有变矮，DTM 没有被本次操作抬高。变化的是 DSM 对这些坐标的数值表达。** 45 m 也未必是那里真实存在的平面。

因此可以说细节被平滑／混合，但要更具体：街道空间可能在 height-field 模型里被“填高”，屋顶峰值被降低，立面位置和街谷宽度也可能变化。它不只是图片看起来模糊，而是后续算法实际读取的数值和几何改变了。

#### 0.5 实际应用中的影响：同一高程差，不同任务含义不同

| 应用 | 这些变化可能带来什么 | 本项目已经证明了吗？ |
|---|---|---|
| DSM 高程取值／局部剖面 | 同一位置返回的表面高程不同；原始窄街可能无法辨认 | P5 已量化这种表达差异 |
| 可视性／SVF | 高处被压低、间距改变会改变遮挡；观察者若也随粗表面升高，会叠加另一效应 | 尚未计算；方向不能由 Δz 直接推出 |
| 太阳直射遮阴 | 障碍角和街谷形态改变，可能改变某时刻是否被遮挡 | 尚未运行，需太阳位置及独立阴影计算 |
| 热舒适／Tmrt | SVF 和遮阴变化可影响辐射输入，另受气象、材料、植被等影响 | 尚未运行，不应由 P5 直接声称温度变化 |
| 地面高程／水流分析 | DSM 混入屋顶时不是 bare-earth terrain；不能直接当 DTM 用 | 属于输入语义选择问题，不能拿本结果当洪水结论 |

SVF 也不是直接太阳阴影或温度。比如窄街中某个时刻太阳刚好沿街道方向照入，仍可能有直射阳光，但总体天空可见程度很低。

#### 0.6 对，这正是你要研究的“误差传播”；定义观察者不是回避偏差
需要先定义比较对象：
\[
S_r=F(G_r,O,\Theta,D),\qquad \Delta S_r=S_r-S_0.
\]
\(G_r\)：各分辨率的障碍表面；\(O\)：固定观察者集合；\(\Theta\)：算法参数、权重与植被策略；\(D\)：共同遮挡域；\(F\)：SVF 实现。

固定 O、Θ、D 后，变化主要对应 G 的输入表达效应。如果默认工具把 O 也改为每幅粗 DSM 的表面，你实际比较的是：
\[
F(G_r,O_r,\Theta,D)-F(G_0,O_0,\Theta,D).
\]
它可以作为另一种 end-to-end workflow sensitivity（端到端流程敏感性）实验，但不能被命名为“同一批固定行人的几何误差传播”。

这不是禁止研究 observer error，而是要把它单独定义：
- Experiment G：固定 XYZ，改变障碍几何。
- Experiment O：固定几何，改变观察者位置／高度。
- Experiment G×O：两者都变，研究交互。
SVF 非线性，三者不能假定简单相加。

**示例（不是实测街道）：** 障碍顶部 30 m、水平距离 10 m，观察者从 1.5 m 被抬到 20 m，障碍仰角从 atan(28.5/10)≈70.7° 变成 atan(10/10)=45°，即使建筑完全没变，看到的天空也会改变。另一方面粗模型若把观察者所在单元填高，固定 XYZ 可能落进模型实体中，此时不是一个正常的室外观察点。

#### 0.7 本次补做的 observer feasibility preflight（已执行，不是 SVF）
仅为说明问题，暂取 \(h=1.5\) m，\(z_o(p)=DTM_{0.5}(p)+h\)。这还不是最终批准的观察高度，更不是独立实测。

| DSM resolution | B 点中 \(z_o>DSM_r(p)\) | 位于或低于局部模型表面 |
|---|---:|---:|
| 0.5 m | 15/15 | 0/15 |
| 1 m | 12/15 | 3/15 |
| 5 m | 4/15 | 11/15 |
| 30 m | 0/15 | 15/15 |

在把 height field 解释为下方不透明实体的前提下，后者不能直接作为外部空气中的固定行人点。这个条件只是必要的局部几何检查，不代表通过后已验证可步行或完整视域正确。

不能悄悄抬高眼睛、把整个粗像元挖空、跳过所在块、把“模型内部”自动填成正常 SVF，或者删掉失败点后仍声称全点集有效。可将此记录为 observation representability failure（观察位置不可表达），报告失效率；若所有点都失败，则共同有效点上的 SVF RMSE 无法定义。

因此当前推荐：
1. 保留 P5 的分辨率表达结果。
2. UMEP 默认模式可先做明确标注的 DSM-surface SVF pilot。
3. 固定眼高 pedestrian SVF 作为有模型能力门槛的下一实验；可能需要保持步行自由空间的几何、向量／体素／网格模型或经过验证的独立观察点射线实现。任何“保留道路”的修正都改变了输入模型，须单独作为实验设置，而不是无记录补丁。

### 阅读提醒：非单调的两种含义
B_open_03 的绝对差值从 5 m 到 30 m 回落；A_edge_04 的带符号差值先为负、再转正，但其绝对差值仍递增。二者不能都称为 absolute-error non-monotonicity；原计算输出的绝对差非单调点列表保持不变。

## 3 Interpretation-log guide

复制下面条目，在此 cell 中逐条补充；不要覆盖自动生成的数值结果或冻结点集。

| 项目 | 你要记录什么 | 与谁比较 |
|---|---|---|
| Observation 观察 | 具体 point ID／地图位置、尺度与数值，先描述看到什么 | 同一点的 0.5 m reference 与 1/5/30 m |
| Mechanism 可能机制 | 屋顶／低处混合、建筑边界、不同支持区域；结合局部图检查 | 同一类别内的多个点及 A-low vs B |
| Alternative explanation 其他解释 | 当前 footprint 与 2020 的错位、树冠、棚架、点位不确定性 | 官方属性、时间记录及未来独立影像 |
| Confidence 可信程度 | numeric QA 已通过；语义／现场证据是否 pending | 逐点 verification log |
| Limitation 限制 | 小样本、非随机、空间相关、partial edge、单一区域 | 所有外推结论 |
| Next test 下一实验 | 扩大共同遮挡域、固定正式行人点、冻结 SVF 参数 | resolution-only SVF reference vs 两个 degraded scenarios |

可用句式：

“在 ___ 点，DSM 由 ___ m（0.5 m）变为 ___ m（30 m），Δz=___ m。该点局部图显示 ___。这与 ___ 混合机制一致，但 ___ 尚未独立核实，因此目前只能解释为 ___。”

英文 notebook Section 15 已根据原有输出填写初始研究日志。该日志将 Observation / Mechanism / Alternative / Confidence / Limitation / Next test 分开；未确认的局部影像仍标记 [check local figure/imagery]。

## 4 T1–T9 pre-SVF tasks

### 3. 下一阶段 tasks：按执行顺序排列

“把观察位置、遮挡环境和模型设置落实”不是一句抽象要求，而是把 O、D、Θ 写成能重建的文件／参数。先解决定义与模型能力，再投入大域计算。

| 顺序 | task | 必须交付的 target | 当前状态 |
|---|---|---|---|
| T1 | 逐点核实 B 与独立证据登记 | 15 点的 keep/exclude/pending、证据和日期 | 只有 desktop screening 已做 |
| T2 | 冻结 observation protocol | XY、地面、眼高、场景、模型适用性及实验命名 | 已做 1.5 m 示例预检查，最终定义未冻结 |
| T3 | 确认 UMEP 能力、软件版本和参数 | 实际安装版本、algorithm ID/help、能力审计 | 已审查官方源码，未确认本机运行环境 |
| T4 | 建立共同遮挡域 | 同一 grid lattice 上的 D_B、边界和数据覆盖 | 尚未生成正式 SVF 域 |
| T5 | 从 mosaic 准备 reference/degraded rasters | 完整支持、无缺测、同域、同原点的各尺度输入 | 当前 core P5 不能直接替代 |
| T6 | 合成几何验证 | 开敞／遮挡／对称／高度逻辑测试记录 | 尚未运行 UMEP 测试 |
| T7 | buffer／角度设置收敛 | 固定模型下的收敛表与资源记录 | 尚未算 SVF |
| T8 | 真实区域小试 → 正式对比 | 合法观察定义下的 SVF、ΔSVF 与有效率 | 尚未运行 |
| T9 | 独立 validation 与解释 | 位置／几何／SVF 各自证据与误差记录 | 后续按结论需要安排 |

#### T1：如何逐点核实？不等于马上每点去现场

**notion：** 核实分为资料检查、独立影像检查、现场检查三个层级；可先在电脑上做。是否必须现场，取决于你最终要声称“候选位置敏感性”还是“已验证的真实行人 SVF”。

| 方法／工具 | required inputs / sources | step-by-step | targets／怎么读 |
|---|---|---|---|
| 属性核查 | notebook Section 8；冻结网络 schema | 核对 route ID、Outdoor/Footway/NonCovered/Enabled、FloorID、AccessTimeID、LevelSource、时间字段 | 这是网络记录事实，不是现场实测 |
| 地图定位 | B 点 EPSG:2326 XY／WGS84 lon,lat；QGIS 或官方地图 | 将点与 footprint／网络叠加；检查是否落在墙内、车道、跨层位置；不因为结果异常就移动点 | pass / fail / unknown；记录原因 |
| 独立影像 | Open3Dhk Streetscape 360；有日期的街景／正射影像；自己的照片 | 定位点 → 看地面和四周 → 记录日期、来源与视角 → 标注檐廊／树冠／桥下／台阶 | 可支撑地物语义与可见遮挡；不自动给出亚米坐标 accuracy |
| 现场复核 | 安全可达位置、地图、量尺／三脚架、照片；必要时专业定位 | 确认行人位置、实测相机高度、拍摄方向／周边；登记定位方法与不确定性 | 支撑当前现场状态；不能倒推 2020 完全相同 |
| 地面高程验证 | 有基准的测量／水准控制、独立 DTM 或测量资料 | 确认 vertical datum、时期和产品来源后再比较 | 若与 CEDD 同源，只是 consistency check |

QGIS 操作（若已安装）：
1. 打开 reference DSM 和官方网络／建筑图层；project CRS 设 EPSG:2326。
2. 将 B 表导出为包含 point_id,x,y 的 CSV，使用 Add Delimited Text Layer，X=x、Y=y、geometry CRS=EPSG:2326。
3. 标注 point_id，放大到每点周围约 25–50 m；核对与 Section 8 的坐标一致。
4. 再打开 [Open3Dhk](https://3d.map.gov.hk/)，搜索附近街道／地标并定位；查看 Streetscape 360 是否覆盖该处。菜单、影像时间和覆盖以实际页面为准。
5. 逐点登记下面字段，不能只打一个总勾。


导出核实用 CSV 的示例（在 B 已存在的 notebook kernel 中手动运行；当前未导出）：
~~~python
import csv
out = ROOT / "data/processed/checkpoints_B_verification.csv"
if out.exists():
    raise FileExistsError("保留已有记录；请换版本名，不覆盖核实工作")
fields = ["point_id","x","y","longitude","latitude","route_id","street",
          "image_source","image_capture_date","check_date","walkable",
          "ground_level","covered","temporal_match_2020","decision","reason"]
with out.open("w",newline="",encoding="utf-8-sig") as f:
    writer=csv.DictWriter(f,fieldnames=fields)
    writer.writeheader()
    for p in B:
        row={key:p.get(key,"") for key in fields}
        row.update(decision="pending")
        writer.writerow(row)
~~~
CSV 中空白字段是等待核实，不是 False，也不是 pass。这里不把 h=1.5 m 写成已批准协议。

**每点记录模板：**
point_id；XY/CRS；lon/lat；route_id；network snapshot date；geometry type；image URL/provider；image capture date；check date；checker；walkable_position；ground/elevated/underground；covered；tree/canopy；access restriction；2020_match；location_uncertainty_m 或 unknown；decision；reason；replacement_id；photo/screenshot reference。

若没有影像或日期，写 unknown，而不是 pass。若需要替换点，保留原 point ID 及排除理由，另建 ID 并重新计算全部尺度。

位置差异可用
\[
d_{xy}=\sqrt{(x_{\rm model}-x_{\rm check})^2+(y_{\rm model}-y_{\rm check})^2}.
\]
但若 check 坐标没有已知精度，这个距离本身不是“绝对定位误差”。手机 GNSS 在街谷可能受遮挡／多路径影响；不能自动当厘米级真值。位置容差应与人行道宽度、建筑边界距离及研究用途一起预先规定。

**Pros：** 桌面便宜，能先剔除明显不合适场景；现场能确认当前真实结构。**Cons：** 当前影像不验证 2020，供应商可能共源，现场定位也有误差；照片语义核查与几何／SVF 数值验证不是同一件事。

#### T2：在哪里找“固定坐标、地面来源、观察高度及场景”？

| 元素 | 从哪里获得 | 它是资料还是研究设置？ | 本项目应怎么做 |
|---|---|---|---|
| XY | 已有 Section 8 的 B 点坐标 | 初始候选资料 | T1 核实后冻结；所有情景同一 XY |
| reference ground z_g | 同坐标的 reference DTM；另查台阶／平台 | 模型输入，不自动是独立真值 | 使用 0.5 m reference DTM 作统一地面基线并注明限制 |
| h_observer | 你研究的传感器／行人观察定义 | 研究设置 | 例如 1.5 m 只是一项可选协议；若拍照验证，使用实测镜头中心高度 |
| scene | 网络属性＋影像／现场 | 语义证据 | ground_outdoor / elevated / covered / under_tree 等；当前 pilot 优先 ground_outdoor |
| reference date | CEDD 产品与影像日期 | 时间范围 | 明确 2020 表达与当前证据的差异 |
| receptor normal | 接收面的朝向 | 模型设置 | 本 pilot 的 planar SVF 用向上的水平面；不是完整人体辐射模型 |

\[
O_p=(x_p,y_p,z_g(p)+h_p),\qquad
C_{p,r}=\mathbf1[z_o(p)>DSM_r(p)].
\]
C 是局部 above-surface compatibility 标记。在普通“表面以下为不透明实体”的 DSM 模型里，C=0 表示外部行人观察点无法被该表示直接容纳；C=1 只是必要条件。

建议写成以下协议（示例，尚未作为正式实验冻结）：
“分析 2020 表面表达对室外地面行人位置的影响。XY 取经核实的 B 点；地面统一来自 reference DTM；示例眼高 1.5 m；所有尺度保持 XYZ。若观察点不在模型自由空间，单独记录该情景不可表达，不抬高观察者或无记录挖空表面。”

**这里必须作出的 methodological choice：**

| 实验路线 | O 如何定义 | 可以用什么工具 | 可支持的结论 |
|---|---|---|---|
| S：DSM-surface SVF | 默认 DSM 表面位置，随各情景表面变化 | 标准 UMEP raster calculator | 不同 DSM 输入导致的端到端表面 SVF 差异 |
| P：fixed pedestrian SVF | 固定 XYZ，统一 reference ground＋h | 已验证支持独立 receptor 的实现／3D geometry 或谨慎开发点射线方法 | 固定行人位置的输入几何效应，前提是观察点在各模型中有效 |
| P+G：保留步行自由空间的模型 | 固定 XYZ，并明确保持道路／局部自由空间的几何规则 | 额外建筑／道路语义或向量／体素模型 | “分辨率＋自由空间保持策略”的实验，须与原始 block mean 分开 |

当前 30 m 的示例 C 全为 0，不能直接承诺路线 P 在三尺度上都有有效 SVF。改成路线 S 是改变实验问题，必须在标题／方法中写清；不是偷偷换目标。

**Pros：** 把几何变化与观察者变化分清，能解释误差传递。**Cons：** 真实固定观察点要求更强的模型能力；粗表示可能本来就不适合窄街，这是研究结果的一部分。

#### T3：“软件版本”是什么？在哪里确认 UMEP 是否支持？

这里包括 QGIS desktop、UMEP for processing plugin、Python/GDAL/NumPy 环境，以及所用 algorithm ID／选项；不是只有 Python 版本。UMEP 原插件、UMEP for processing、独立 SOLWEIG package 不应混成一个版本号。

**本次已审查的证据（2026-10-26）：**
- [官方手册](https://umep-docs.readthedocs.io/en/latest/pre-processor/Urban%20Geometry%20Sky%20View%20Factor%20Calculator.html)：描述由 ground/building DSM 生成 pixel-wise SVF，153 或 655 shadow-image 方法及可选植被。
- [QGIS 官方插件目录](https://plugins.qgis.org/plugins/processing_umep/)：本次页面列出的 stable 为 3.0；不等于已安装版本。
- [官方仓库固定快照](https://github.com/UMEP-dev/UMEP-processing/tree/a7798db1698c29fa5ba667e082e7ad564c20e8e8)：main commit a7798db1698c29fa5ba667e082e7ad564c20e8e8，提交日期 2026-09-24，metadata 标记 3.0.3。main 开发状态不等于插件目录的发布包。
- 本次未在检查的常用应用／QGIS profile 路径确认到用户实际运行的 QGIS/UMEP。因此下面属于核对步骤，不能称为本机已配置完成。

**直接查看源码：**
[Processing algorithm](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/preprocessor/skyviewfactor_algorithm.py)；
[SVF functions](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/functions/svf_functions.py)；
[shadow functions](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/util/shadowingfunctions.py)。

| 发现 | 对本项目的含义 |
|---|---|
| 标准 raster 分支以 DSM 本身作接收表面，未见普通固定 XYZ 行人 receptor 参数 | 不能仅输入 DSM 就称为 1.5 m pedestrian SVF |
| INPUT_SVFHEIGHT 标签为墙面温度方案的 elevation steps | 不是行人眼高；不能填 1.5 就认为解决了 |
| INPUT_THEIGHT 为树干区相对冠层高度百分比 | 不是行人高度 |
| INPUT_DEM 在该快照用于 wall scheme | 输入 DTM 不自动证明标准 SVF 使用 reference DTM＋眼高 |
| ANISO 选择 153 vs 655 方案 | 并非“设置观察方向”；应核对实际参数说明 |
| 标准参数没有普通 radius/Rmax 控件 | 不能凭空传入 MAX_DISTANCE；主要通过输入域控制并做收敛 |
| 预处理将 NoData 等值改为 0，并可能平移负高程 | 不应让生产输入依赖这种缺测行为；先阻止重要区域 NoData |
| 153 路径分配三个 rows×cols×153 的默认浮点数组 | 需做内存预检，不能只按 TIFF 文件大小估计 |

**在 QGIS 中操作：**
1. About QGIS 记录完整版本；Plugins 的插件管理器中记录 UMEP for processing 的安装版本。
2. 打开 Processing Toolbox，搜索 Sky View Factor；使用 processing 版本，查看 Help 与 Advanced 参数的准确标签。
3. 在 QGIS Python Console 运行下面“发现式”查询。它需要 QGIS 自身 Python，不是在项目普通 .venv 中执行。

~~~python
from qgis.core import Qgis, QgsApplication
import processing
import sys
import numpy as np
from osgeo import gdal

print("QGIS:", Qgis.QGIS_VERSION)
print("Python:", sys.version)
print("NumPy:", np.__version__)
print("GDAL:", gdal.VersionInfo("--version"))

algs = [
    a for a in QgsApplication.processingRegistry().algorithms()
    if "sky view factor" in a.displayName().lower()
]
for a in algs:
    print(a.id(), a.displayName())
    for p in a.parameterDefinitions():
        print(p.name(), p.description(), p.defaultValue())
## 如果只有一个并确认是 UMEP：
## processing.algorithmHelp(algs[0].id())
~~~

4. 保留 console 输出、参数截图、插件 metadata 或安装包校验值。
5. 查明参数是否真正进入 observer 的 Z／射线起点计算，而不是只看参数名。
6. 用 T6 的合成几何与不同观察高度测试验证。若没有独立 receptor 功能，选择路线 S 或进一步实现路线 P；不要声称工具已支持。

**Pros：** UMEP 有清晰的官方流程、成熟的表面 SVF；代码可审计。**Cons：** 默认模型语义未必符合固定行人，版本／分支差异需要核对，不能把 SOLWEIG 人体参数当成预先计算 SVF 的眼高设置。

#### T4：建立共同遮挡计算域，究竟是什么？如何建立？

core 是评价范围；遮挡域 D_B 是 core 加外围 B m 的真实城市表面。外围包含参与遮挡的建筑／地形，core 本身也属于 D_B。外围不是“空白补边”。

| inputs / sources | methods／tools | target | interpretation |
|---|---|---|---|
| config 的 core、现有 DSM/DTM mosaic | 外扩矩形＋共同网格 lattice 对齐；rasterio.windows | 不同尺度覆盖完全相同的 D_B | 同一 B 内相同物理边界；跨 B 保持相同网格相位 |
| origin O、目标尺度 | 用 L=30 m 作共同整块边界 | 各尺度的宽高都是整数块 | 这里 0.5/1/5/30 都整除 L，不能随意换成不整除尺度后沿用假设 |
| mosaic bounds 和 mask | bounds containment、masked read | 请求范围内有真实数据 | 矩形在 mosaic bounds 内不保证其中所有像元都有数据 |

矩形外扩：
\[
D_B^*=[x_w-B,y_s-B,x_e+B,y_n+B].
\]
固定 lattice anchor \(O=(o_x,o_y)\)，L=30 m：
\[
x_w'=o_x+L\lfloor(x_w-B-o_x)/L\rfloor,\quad
x_e'=o_x+L\lceil(x_e+B-o_x)/L\rceil,
\]
Y 的 south 用 floor，north 用 ceil，锚点仍为 o_y。对齐只改变域边界的选择，不平移建筑坐标或观察点。

以 P5 原点和实际 core 为基础，几何计算得到：

| B | 对齐后的 D_B [west,south,east,north] | 0.5 m shape |
|---|---|---|
| 120 m | [835137.5,819652.5,835887.5,820402.5] | 1500×1500 |
| 240 m | [835017.5,819532.5,836007.5,820522.5] | 1980×1980 |
| 360 m | [834897.5,819412.5,836127.5,820642.5] | 2460×2460 |

这些是已计算的候选几何范围，不是已生成的 SVF 输入或已证明足够的 buffer。B240 与原 acquisition 不完全相同，部分边界略超原 acquisition，所以必须从 mosaic 读，不能假定原 acq 可以直接代用。

教学代码（在现有 notebook 前面的变量已运行后；**尚未生成正式输入**）：
~~~python
from math import floor, ceil
import numpy as np
import rasterio
from rasterio.windows import from_bounds, Window

anchor_x, anchor_y = transform.c, transform.f
L = 30.0

def aligned_domain(core, buffer_m):
    return (
        anchor_x + L * floor((core.left-buffer_m-anchor_x)/L),
        anchor_y + L * floor((core.bottom-buffer_m-anchor_y)/L),
        anchor_x + L * ceil((core.right+buffer_m-anchor_x)/L),
        anchor_y + L * ceil((core.top+buffer_m-anchor_y)/L),
    )

domain = aligned_domain(bounds, 240)
mosaic_path = ROOT / "data/processed/cedd2020_dsm_mosaic_0p5m.tif"
with rasterio.open(mosaic_path) as src:
    assert src.crs.to_epsg() == 2326
    assert src.transform.a == 0.5 and src.transform.e == -0.5
    w,s,e,n = domain
    assert src.bounds.left <= w < e <= src.bounds.right
    assert src.bounds.bottom <= s < n <= src.bounds.top
    win = from_bounds(w,s,e,n,transform=src.transform)
    numbers = np.array([win.col_off,win.row_off,win.width,win.height])
    assert np.allclose(numbers,np.rint(numbers),rtol=0,atol=1e-7)
    win = Window(*map(int,np.rint(numbers)))
    ref_domain = src.read(1,window=win,masked=True).astype(float).filled(np.nan)
    domain_transform = src.window_transform(win)
    assert np.isfinite(ref_domain).all(), "Stop: resolve missing coverage first"
~~~

DTM 用同一 window／相同网格读出，并检查 transform、shape、CRS。若有缺测，不补 0，不让 UMEP 替你“解决”；先查覆盖、源瓦片或另选可支持的域。不要直接重投影造成半像元相位改变。

**Pros：** 真实外围遮挡、各情景边界可比。**Cons：** 数据和计算量变大，有限域仍是近似，外域是否足够需 T7 检查。

#### T5：准备 SVF 输入与 QA——和目前 P5 有何不同？

当前 P5：core-only block mean，边缘 valid-only partial means，适合解释采样效应。
下一阶段：D_B 的所有边界都是共同 L 的整块边界，真实外围数据读入，目标网格可得到完整 blocks。

| 操作 | 函数／输入 | target／检查标准 |
|---|---|---|
| 重新聚合 | block_mean(ref_domain,domain_transform,r)；直接从 0.5 m 到 1/5/30 | 每个场景完整支持；不能拿旧 core 粗图放大填外圈 |
| 检查几何 | array_bounds、transform、shape、crs | 同一 D_B，分辨率精确为目标值，网格 lattice 相同 |
| 检查缺测 | isfinite、count／coverage | 分析计算域尽量无缺测；需要处理的任何 NoData 明确记录 |
| 栅格写出 | rasterio.open(mode='w')；GeoTIFF、LZW、tiled、float32 或明确选择 float64 | 为 QGIS/UMEP 提供实际文件；保持 NoData 元数据 |
| 固定观察点 | 同一个经核实点表 | 坐标不变，路线 P 还需固定 ground/Z 和 free-space 检查 |
| 输出记录 | manifest | 源 hash、bounds、origin、r、算子、dtype、nodata、版本 |

~~~python
domain_scenarios = {}
for r in (0.5,1,5,30):
    result = block_mean(ref_domain,domain_transform,r)
    assert np.all(result["coverage"] == 1)
    np.testing.assert_allclose(
        array_bounds(*result["z"].shape,result["transform"]),
        domain,rtol=0,atol=1e-8
    )
    domain_scenarios[r] = result
~~~

正式导出时建议另存 data/processed/svf_inputs/B240/ 下，命名包含 scenario、r、buffer；这是**建议的未来目录，当前尚未生成**。以源 profile 为基础更新 height/width/transform/dtype/nodata，不能只改数组大小却不更新 transform。


示例导出代码（只有前述 D_B 与 QA 都通过后才手动执行；当前没有运行）：
~~~python
from pathlib import Path
outdir=ROOT / "data/processed/svf_inputs/B240"
outdir.mkdir(parents=True,exist_ok=True)
with rasterio.open(mosaic_path) as src:
    base_profile=src.profile.copy()
for r,result in domain_scenarios.items():
    output=outdir / f"cedd2020_dsm_B240_{r:g}m.tif"
    if output.exists():
        raise FileExistsError(output)
    profile=base_profile.copy()
    profile.update(driver="GTiff",height=result["z"].shape[0],
        width=result["z"].shape[1],count=1,dtype="float32",
        transform=result["transform"],crs="EPSG:2326",nodata=-9999.0,
        compress="lzw",tiled=True,blockxsize=256,blockysize=256)
    with rasterio.open(output,"w",**profile) as dst:
        dst.write(np.where(np.isfinite(result["z"]),
                           result["z"],-9999).astype("float32"),1)
## 再逐个重开检查 CRS/res/bounds/NoData，记录输出 hash。
~~~
Float64 计算转 float32 存储会产生小的舍入，须记录 dtype；这通常远小于此例几何简化，但不能把存储类型叫作传感器精度。

若使用 canopy DSM / trunk DSM，所有同次输入必须与该尺度的 ground/building DSM 同 grid。CEDD DSM 可能已包含树冠；没有分离前，不能一边把它当纯建筑，一边再叠加相同树冠，也不能因为未输入 CDSM 就声称没有植被。

当前可选 baseline 是 opaque observed-surface（观测上表面全部不透明）的明确近似；它可能包含树冠，不是 building-only，更不是有透光率的精细树木模型。

**Pros：** 边缘与输入语义受控。**Cons：** block mean 仍可能消除窄街自由空间；完整支持不能解决 T2 的观察者陷入模型内部问题。

#### T6：SVF 是如何计算的？先做哪些简单测试？

本教程与 UMEP 手册采用 upward horizontal planar view factor（向上水平面的辐射视角因子）定义：
\[
S=\frac1\pi\int_0^{2\pi}\int_0^{\pi/2}
V(\alpha,\phi)\sin\alpha\cos\alpha\,d\alpha\,d\phi.
\]
α 是从水平面起的仰角；φ 是方位角；V=1 表示该方向天空可见，0 表示被挡。cosα 来自立体角元素，sinα 来自水平接收面的余弦投影。结果无单位，范围 0–1。

**不要直接混用** \(\Omega_{\rm visible}/2\pi\) 的未投影天空立体角比例。它与 planar SVF 的权重不同。任意鱼眼图上的白色像素比例也不自动等于这里的 S。

对于平面、外围不透明、每个方位有单一 horizon elevation α_h 的情形：
\[
S=\frac1{2\pi}\int_0^{2\pi}\cos^2\alpha_h(\phi)\,d\phi.
\]
离散近似：
\[
S\approx\sum_j w_jV_j,\quad \sum_j w_j=1,\quad
w_j=\frac{\Delta\phi_j}{2\pi}
(\sin^2\alpha_{j,\rm high}-\sin^2\alpha_{j,\rm low}).
\]
天空 patch 不是地面的 raster block；153 个方向也不是 153 m。权重来自角度与接收面，不是由本次样本的 RMSE 拟合。UMEP 的 annulus_weight() 用环带权重累计各方向 shadow visibility；实际版本和方向划分要冻结。

| 测试 | input | expected target／结果标准 | why |
|---|---|---|---|
| flat open | 常数 DSM=5 m，无树、无障碍 | interior S≈1，范围在 [0,1]；先查浮点容差 | 验证基础开敞值 |
| circular basin/ring | 内部平坦，半径 R 后统一升高 H | 中心理论 \(S=R^2/(R^2+H^2)\)；随 r／角度离散检查近似误差 | 有可推导的遮挡基准 |
| height monotonic | 同几何 H=10/20/40 m | R=20 m 时中心理论 0.8/0.5/0.2，输出应整体随 H 不增 | 检查遮挡高度方向 |
| symmetric／rotation | 对称 courtyard、旋转 90° | 中心 isotropic 接近一致，N/E/S/W 相应置换 | 检查方向与数组朝向 |
| vertical translation | 所有地面与障碍同加 100 m | 相对几何不变，S 应近似不变；浮点可用 1e−5 作诊断阈值 | 避免 datum 与相对几何混淆 |
| observer height | 仅在明确支持独立 receptor 的实现中改变 z_o | 相同 XY／障碍，改变 h 后符合可见性预期 | 不能通过给整幅 DSM 加 h 来模拟抬眼高 |

圆形解析式来自 uniform horizon \(\alpha_h=\arctan(H/R)\)，代入 cos² 即可。栅格圆边界和角度采样会有离散误差，153 方案可能出现几个百分点的偏差；应报告误差和收敛，不能仅因为不等于解析小数就认定 bug。可预先用 0.06 作为此小型 ring 测试的探索性差异阈值，同时再用更细空间／角度设置检查；这是本项目试验门槛，不是官方精度保证。

生成 toy 输入的示例（尚未写文件／运行 UMEP）：
~~~python
import numpy as np
from rasterio.transform import from_origin
n=201
cell=0.5
yy,xx=np.mgrid[0:n,0:n]
rho=np.hypot((xx-n//2)*cell,(yy-n//2)*cell)
flat=np.full((n,n),5.0,dtype="float32")
R=20.0
ring=5.0 + np.where(rho>=R,20.0,0.0)
toy_transform=from_origin(835000,820500,cell,cell)
expected_center_svf=R**2/(R**2+20.0**2)  # 0.5
## 将 flat / ring 另存 synthetic 专用目录；绝不覆盖真实 CEDD。
~~~

在 UMEP：
1. 把 toy GeoTIFF 加入 QGIS。
2. 从 Processing Toolbox 打开已核对的 Sky View Factor。
3. 输入 building/ground DSM；CDSM/TDSM 留空（toy 无树）；wall scheme 关闭。
4. 先选择一种 153/655 方案，保存完整参数；输出到各 toy 独立文件夹。
5. 检查中心位置及 interior，读取 total SVF，不把 directional SVF 混作 total。
6. 再改变 H／旋转／整体垂直平移；只改变这一个因素。
7. 若失败，先查工具版本、NoData、CRS／单位、方向、模型语义；不要直接用真实地图“看着合理”替代测试。

Python 调用需在 QGIS console 发现实际 algorithm 后使用：
~~~python
## 在 T3 已找到的 UMEP algorithm 上；这是示例，不是已执行结果。
alg = algs[0]  # 仅当已确认唯一且是正确 UMEP 工具
keys={p.name() for p in alg.parameterDefinitions()}
params={
    "INPUT_DSM": "/absolute/path/to/synthetic_flat.tif",
    "INPUT_CDSM": None,
    "INPUT_TDSM": None,
    "INPUT_THEIGHT": 25,  # 树干百分比，toy 未使用
    "TRANS_VEG": 3,      # toy 未使用
    "ANISO": True,       # 153 方法；先确认实际帮助说明
    "OUTPUT_DIR": "/absolute/path/to/synthetic_flat_output",
    "OUTPUT_FILE": "/absolute/path/to/synthetic_flat_output/total_svf.tif",
}
if "WALL_SCHEME" in keys:
    params["WALL_SCHEME"]=False
## 确认所有键和必需默认值，再执行：
## result=processing.run(alg.id(),params)
~~~

这里保留 absolute/path 是手动示例占位符，不是已创建文件。实际项目应从 ROOT 拼路径并记录日志。不要把示例参数传给不匹配的插件版本。

**Pros：** 有已知答案或方向可校验，能提前发现模型语义错误。**Cons：** 简单场景通过不代表复杂城市准确；153/655 差异包含数值角度设置，不能与分辨率效应混在一起解释。

#### T7：buffer sensitivity／convergence check 是什么？怎么做？

它回答：“再加入更远的真实建筑／地形，core 内的 SVF 还会明显变化吗？”不是看 raster 是否变大，也不是地面高程均值是否稳定。

| inputs | 固定什么 | 改变什么 | targets |
|---|---|---|---|
| 同源 mosaic、同一 r、同一观察协议、同一有效点集 | O、Θ、r、网格 lattice、植被策略 | D_120 → D_240 → D_360 | 每点 SVF、相邻域差值、p95／max、时间和 peak memory |

\[
d_{p,k}=S_{B_k}(p)-S_{B_{k-1}}(p),\quad
C_{95,k}=Q_{.95}(|d_{p,k}|),\quad C_{\max,k}=\max_p|d_{p,k}|.
\]
可预先设探索性门槛 \(C_{95}<0.005,\ C_{\max}<0.01\)，并要求两次扩大均稳定；这些不是官方通用阈值，应与研究的 ΔSVF=0.05 关注尺度和资源一起解释。15 点的 p95 很接近极端点，需同时检查 max 及点图。

步骤：
1. 先用 toy 和小范围 reference 确认运行环境。
2. 几何／NoData QA 通过后，分别构建三个 D_B。
3. 先在可负担的 5 m 网格试运行，估计资源；它不能证明 0.5 m reference 已收敛。
4. 对最终报告的 reference 和 degraded scenarios 检查域敏感性。一次只改变 B。
5. 同一固定点／同一核心区域汇总；路线 P 仅对模型中合法的观察点计算，另报失效率。
6. 若 360 m 与 240 m 仍变化较大，则范围尚不足。尝试更大可覆盖域、追加数据或将“截断敏感性未收敛”如实报告。
7. 理想固定几何与观察者下，加入更多不透明障碍不会增加 SVF；若数值明显反向，查网格相位、参考高度、数据变更和算法离散误差。
8. 不能只试两个域恰好相近就宣布全球收敛；也不能把当前数据边界当成已知物理遮挡半径。

**资源判断：**
拿到实际 SVF 后的汇总示例（不是已计算的 SVF）：
~~~python
## svf_by_buffer[B] 必须是同一 resolution、同一协议、同一合法 point ID 顺序的数组。
## 无结果／不合法的点应另报 coverage，不能直接当 0 或用 nanmean 隐去。
def compare_buffers(svf_by_buffer):
    records=[]
    ordered=sorted(svf_by_buffer)
    for previous,current in zip(ordered,ordered[1:]):
        a=np.asarray(svf_by_buffer[previous],dtype=float)
        b=np.asarray(svf_by_buffer[current],dtype=float)
        assert a.shape==b.shape and a.size>0
        assert np.isfinite(a).all() and np.isfinite(b).all()
        change=np.abs(b-a)
        records.append(dict(previous_m=previous,current_m=current,
            p95_absolute_change=float(np.quantile(change,0.95)),
            max_absolute_change=float(change.max())))
    return records
~~~

本次审查的 153 源码为三套默认 float64 shadow stacks 分配约
\[
M_{\rm stacks}\approx 3N_{\rm cells}\times153\times8\ {\rm bytes}.
\]

| B | reference pixels | 单是三套 stacks 的估算 GiB |
|---|---:|---:|
| 120 m | 2,250,000 | 7.69 |
| 240 m | 3,920,400 | 13.41 |
| 360 m | 6,051,600 | 20.70 |

这是基于所查源码的估算，不是本机实测；还没有计其他数组。压缩 TIFF 只有几 MB 不代表运行只用几 MB。官方手册也提醒大图计算和分块问题。

若内存不够：先小域测试；评估同一版本中更少保存三维 shadow stacks 的方案（例如所查 655 路径，仍需实测）；全情景冻结同一数值设置。只做 SVF 时不必为了后续 SOLWEIG 强行保存全部 anisotropic shadows。若分块，每个 tile 必须有足够 halo 或使用共同遮挡数据，不能把每个 tile 当孤岛。不能默认 Mac 具备受支持的 GPU。

**Pros：** 将边缘截断误差与 resolution error 分开。**Cons：** 昂贵；有限试验只能支持所测范围／参数下的稳定性，不能证明外界永不影响。

#### T8：真实区域小试 → reference＋两个 degraded inputs

输入：已核实或明确标注候选的 B、冻结的观察协议、共同 D_B、QA 合格的各尺度 DSM、同一软件／算法参数。
先选 3–5 个不同场景点排查流程，再运行完整既定点集，不能根据 SVF 结果好坏挑正式点。

| 任务 | method／函数 | target／读法 |
|---|---|---|
| reference 运行 | UMEP surface branch，或已验证的固定 receptor 实现 | total SVF；路线、观察高程和有效性必须随结果保存 |
| degraded 运行 | 同样 F、Θ、D，只改 G_r | 两个尺度；例如 1/5 m 或 5/30 m，需先写明目标；不能保证 30 m 固定行人合法 |
| 固定点取值 | rasterio.sample/rowcol；固定 receptor 模式则直接输出点值 | query 坐标一致；栅格取值仍代表该 cell 的接收位置，非精确点内插 |
| 对比 | numpy 误差指标 | ΔSVF、bias/RMSE、阈值率、有效率 |
| 绘图 | reference map、Δ map、指标 vs r | 同 core、同点集、同色标规则；保留不合法／缺测 mask |

重要：默认 UMEP 的像元接收位置在不同网格中随像元中心与表面变化。即使 sample() 用同一 XY 查询，选到的也可能是附近不同 cell-centre receptor 的结果；这叫 fixed-query raster comparison，不等于精确相同 XYZ 的 physical receptor comparison。

\[
e_{p,r}=S_r(p)-S_0(p),\quad
Bias_S=\tfrac1n\sum e,\quad RMSE_S=\sqrt{\tfrac1n\sum e^2},
\]
\[
P_{0.05}=\frac{\#\{p:|e_{p,r}|>0.05\}}{n},\quad
P_{\rm invalid,r}=\frac{\#\{\text{原冻结点中该情景不合法}\}}{N_{\rm frozen}}.
\]
ΔSVF=0.05 是绝对 0.05，不是相对误差 5%；S0 很小时相对百分比可能不稳定。所有 SVF 指标无单位。

若算 rank membership change，先规定参照最小 10% 集合 L0、每情景同样大小集合 Lr、n 和 ties 处理：
\[
R_{\rm leave}=\frac{|L_0\setminus L_r|}{|L_0|}.
\]
这是“原来最封闭组里有多少成员离开”，不是所有点的排序相关系数。只有 15 点时 10% 约 1–2 点，指标很不稳定，应只作探索，后续正式街道点集才适合更充分分析。若点集随情景因 invalid 改变，不能不说明就直接比较 rank；可以用共同有效子集并另外报告覆盖率，若为空则该统计不可计算。

**Pros：** 真正进入 DSM 表达→SVF 输出差异链。**Cons：** reference 仍非真值，默认表面模式含观察者变化；仅有 15 点很难支持总体排名结论。

#### T9：独立证据怎样验证位置、结构和 SVF？分别要什么数据？

| 验证对象 | 需要的数据 | 操作／方法 | target／结果解释 | pros / cons |
|---|---|---|---|---|
| 行人位置语义 | 有日期的独立街景／自己的现场照片 | 核对点在人行道、室外、地面、是否有盖 | 逐点 pass/fail/unknown | 便宜；不等于厘米级坐标验证 |
| XY 定位 | 独立测量／可靠控制，记录方法与不确定性 | 同基准比较 d_xy，查是否跨到墙或车道 | 坐标差及不确定性 | 可量化；城市 GNSS 需谨慎 |
| ground height | 有 HKPD 等基准的水准／测量或独立地面资料 | 同时期、同点、同高程基准后比较 | 高程 bias/RMSE | 不要用未经转换的手机海拔 |
| 障碍结构 | 独立建筑高度／footprint、TLS/MMS／地面测量、日期匹配影像 | 检查立面位置、楼高、树冠、平台与空隙 | 几何差异和缺失结构 | 时间与成本较高；同源 3D 产品不完全独立 |
| SVF | 同 XYZ／高度的校准鱼眼图或独立几何计算 | 水平向上、180°有效视场、镜头投影校准、天空分割、权重积分 | \(S_{\rm model}-S_{\rm obs}\) 与观测不确定性 | 可验证输出；投影／分割／时期差异需记录 |

鱼眼照片不是随便拍一张再数白像素。一般形式：
\[
S_{\rm photo}\approx
\frac{\sum_i sky_i\cos\theta_i\,\Delta\Omega_i}
{\sum_i\cos\theta_i\,\Delta\Omega_i}.
\]
θ 从天顶起，sky_i 是天空分类，ΔΩ_i 来自镜头像素到立体角的校准。equidistant 与 equisolid 投影不同，权重也不同。全景拼图若相机位置与观察点不一致，不能当该点精确 SVF 测量。

步骤：
1. 选择少量不同形态验证点，不只选最容易拍的开放点；保留与调参点的区分。
2. 固定／实测相机镜头中心高度、位置、朝向和水平状态，记录日期。
3. 保留原图和校准信息，分割天空／建筑／植被，人工复核树叶和高亮墙面。
4. 按与模型一致的 planar SVF 定义计算，而不是任意 white-pixel ratio。
5. 同点比较 S_model 与 S_obs；报告差异、照片定位／高度／分割不确定性。
6. 当前照片与 2020 城市不同之处列为 temporal mismatch，不强行归咎于分辨率。
7. 若用观测调了模型参数，另留未调参点作 validation，不能同一批点既调参又报独立检验。

相关原始方法入口：[Reading SVF 软件与照片方法说明](https://urban-meteorology-reading.github.io/SVF.html)；Grimmond et al. (2001) 与 Lindberg and Grimmond (2010)，见参考文献。

### 原 Section 15：下一步研究准备
1. 完成 B 的外部核实／排除记录，冻结正式行人点和地面＋观察高度定义。A 为机制诊断，不拿屋顶点当行人。
2. 从 mosaic 建立一致的外部遮挡计算域，检查 buffer 收敛；先计算后汇总同一 core，不把孤立 core 当完整城市环境。
3. 固定 SVF 算法、天空方向／patch 权重、搜索距离、植被及 NoData 策略，先运行 reference 与两个 degraded inputs。
4. 在同一有效点集比较 bias、RMSE、阈值超限率和 rank membership change。那时变量是无量纲 SVF；不能与本页的 m 单位高程指标混用。
5. 当前 P5 控制算子与原点；把不同算子、grid phase、LoD、植被、多层空间、Monte Carlo 分成后续可识别的实验，不一次混入所有变化。
6. PhD 贡献逐步建立：先证明可复现 pipeline，再确定哪些形态／场景敏感、为什么、何时需要更精细输入，最后检验跨场地适用性。当前图表本身不能证明新颖性或泛化。

### 研究安排与当前不做的事项
1. 先读第 0 节，修正“真实误差”“系统性”“固定行人”的表述。
2. 开始 notebook Section 15 的 interpretation log；使用具体 point ID 和数值。
3. 逐点推进 T1 的影像／位置核实表，未知项保留 unknown。
4. 写 T2 的 observation protocol：先决定要做 surface SVF pilot，还是固定 XYZ pedestrian 实验；后者不能绕过表示可行性。
5. 核对实际 QGIS/UMEP 环境与参数，完成 T6 小型合成测试。
6. 再准备完整 D_B 输入与 buffer 检查，最后进入真实区域 SVF 比较。

当前暂不需要：气象时间序列、材料反照率、完整 SOLWEIG 热舒适参数、Monte Carlo、全部 LoD／树种、跨城市推广。它们会引入新的问题与输入，不是完成这一轮 geometry/SVF pilot 的前提。若仅算几何 SVF，不需要某个具体时刻的太阳位置；算 direct shade 或 Tmrt 才进入相应数据需求。

**限制说明的合格例子：**
“本结果使用单一 Mong Kok core、目的性分层样本与当前网络辅助解释 2020 DSM；reference 为高分辨率产品而非独立真值。建筑高度／间距为 proxy。固定地面＋1.5 m 的示例中，30 m 块均值无法容纳所选 B 点作为外部空气观察点。因此本阶段报告表面表达差异和表示可行性，尚不报告经过独立验证的 pedestrian SVF bias。”

**对你提供英文段落的修正版（可用于当前阶段）**：
“Aggregating the 0.5 m CEDD 2020 DSM over a 0.250 km² Mong Kok core to 1, 5 and 30 m increased full-core representation RMSE relative to the native DSM from 4.98 m at 1 m to 24.35 m at 30 m. At the selected checkpoints, 30 m values increased by 21.97 m on average at footway candidates and decreased by 39.04 m at roof interiors. These scene-dependent changes are consistent with averaging high and low surfaces within coarse cells. They quantify differences from the reference representation, rather than independently validated errors relative to reality. SVF propagation has not yet been computed; its interpretation requires an explicit observer definition and checks that the chosen observation positions remain representable in each input model.”

## 5 Packages

- `rasterio`：只读 GeoTIFF、CRS／transform、坐标取值、建筑 rasterization；[Transforms](https://rasterio.readthedocs.io/en/stable/topics/transforms.html)、[Resampling](https://rasterio.readthedocs.io/en/stable/topics/resampling.html)。
- `numpy`：分块 sum/count、缺测处理、局部窗口、分位数、距离与指标计算；[reshape](https://numpy.org/doc/stable/reference/generated/numpy.reshape.html)。
- `matplotlib`：地图／曲线与小图；`matplotlib.path` 用于 ESRI polygon hole 归属测试。
- `pyproj`：EPSG:2326 → WGS84 的报告坐标转换，不改变分析网格。
- Python standard library（无需额外安装）：`json/gzip/base64/hashlib` 保存／验证快照；`urllib` 保留下载方法；`datetime/collections/pathlib` 管理日期、统计与路径。
- Markdown：解释与日志的文本格式，不是额外的地理计算软件；本 notebook 不需要 pandas/scipy/shapely/GDAL Python bindings。

## 6 References

1. UMEP developers (n.d.) *Urban Geometry: Sky View Factor Calculator*. UMEP Manual. Accessed 26 October 2026. [Manual](https://umep-docs.readthedocs.io/en/latest/pre-processor/Urban%20Geometry%20Sky%20View%20Factor%20Calculator.html). 本教程用于核对输入语义与方法入口；具体版本行为另外查源码。
2. UMEP developers (2026) *UMEP-processing*, commit a7798db1698c29fa5ba667e082e7ad564c20e8e8. [Repository snapshot](https://github.com/UMEP-dev/UMEP-processing/tree/a7798db1698c29fa5ba667e082e7ad564c20e8e8). 已读取 skyviewfactor_algorithm.py、svf_functions.py、shadowingfunctions.py 和 metadata；不等于本机运行验证。
3. Lindberg, F. and Grimmond, C.S.B. (2010) ‘Continuous sky view factor maps from high resolution urban digital elevation models’, Climate Research, 42(3), pp. 177–183. doi:10.3354/cr00882. [Author institution record](https://kclpure.kcl.ac.uk/portal/en/publications/continuous-sky-view-factor-maps-from-high-resolution-urban-digita/). 本次读取作者机构摘要与元数据；全文抓取未成功，不声称逐页阅读全文。
4. Stewart, I.D. and Oke, T.R. (2012) ‘Local Climate Zones for Urban Temperature Studies’, Bulletin of the American Meteorological Society, 93(12), pp. 1879–1900. [doi:10.1175/BAMS-D-11-00019.1](https://doi.org/10.1175/BAMS-D-11-00019.1). 用于形态描述背景，不用于直接给本次 15 点赋 LCZ。
5. Grimmond, C.S.B., Potter, S.K., Zutter, H.N. and Souch, C. (2001) ‘Rapid methods to estimate sky-view factors applied to urban areas’, International Journal of Climatology, 21, pp. 903–913. [Author-group software/reference page](https://urban-meteorology-reading.github.io/SVF.html). 本次使用该官方方法入口，未宣称阅读全文。
6. Lands Department (n.d.) *3D Pedestrian Network* and *Building*. CSDI Portal. Accessed 26 October 2026. 链接见第 1 节；原始查询快照已在 notebook 冻结。
7. Lands Department (n.d.) *3D Mapping*; *Suggested Procedures for GPS Height Transformation within a Small Local Area*. Accessed 26 October 2026. [3D / Streetscape](https://www.landsd.gov.hk/en/survey-mapping/mapping/3d-mapping.html), [Height procedures](https://www.geodetic.gov.hk/en/gi/height_transf.htm).
8. QGIS project (n.d.) *UMEP for processing — plugin repository*. Accessed 26 October 2026. [Plugin listing](https://plugins.qgis.org/plugins/processing_umep/). 发布目录版本不等于 main commit 或本机版本。
9. Rasterio developers (n.d.) *Transforms; Windowed reading and writing; Resampling*. [Transforms](https://rasterio.readthedocs.io/en/stable/topics/transforms.html), [Windows](https://rasterio.readthedocs.io/en/stable/topics/windowed-rw.html), [Resampling](https://rasterio.readthedocs.io/en/stable/topics/resampling.html). 本教程主要解释已执行代码的实际行为，不能把它理解为 GDAL 所有重采样方式均等价。

本文件中的 1.5 m 眼高、pilot 形态阈值、buffer 候选与收敛阈值都是明确标注的项目选择／示例，不是数据产品自带的真值或软件官方精度保证。


### 本次迁移对应表 / Cross-reference map

| Notebook section | Tutorial section |
|---|---|
| 1–14, 18 | 1（逐节说明）；2（数值解释） |
| 15 Interpretation log | 3（指导表与句式模板） |
| 原 15 下一步研究准备 | 4 |
| 原 15 Packages 各自做什么 | 5 |
| 原 16 完整教程 A | 0（概览／术语）、1（逐步说明）、2（解释）；日志相关说明保留于 1 与 3 |
| 原 17 完整教程 B | 4（T1–T9）、6（原参考资料） |
| 5 原始来源与引用 | 1（原说明）、6（参考资料汇总） |

迁移检查：原 notebook 所有 Markdown 的非标题内容块均已在本教程保留；英文 notebook 的正文段落与本教程没有逐字重复。现有所有外部 URL 集合保持不变，未添加或改写引用链接。
