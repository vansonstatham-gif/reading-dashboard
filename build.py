"""生成阅读看板 index.html：拉微信读书数据 → 渲染模板。

用法：python build.py
依赖：环境变量 WEREAD_API_KEY（微信读书 API Key，wrk- 开头）
输出：index.html + data.json（数据快照，调试用）
"""
import json
import os
from datetime import datetime

import requests

GATEWAY = "https://i.weread.qq.com/api/agent/gateway"
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.environ.get("WEREAD_API_KEY", "").strip()
if not KEY:
    _kf = os.path.join(HERE, ".weread_key")
    if os.path.exists(_kf):
        with open(_kf, encoding="utf-8") as f:
            KEY = f.read().strip()


def call(api_name, **params):
    body = {"api_name": api_name, "skill_version": "1.0.4"}
    body.update(params)
    r = requests.post(
        GATEWAY,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
        json=body,
        timeout=30,
        proxies={"http": None, "https": None},
    )
    r.raise_for_status()
    d = r.json()
    if d.get("errcode"):
        raise RuntimeError(f"{api_name} 返回错误: {d.get('errmsg')} (errcode={d.get('errcode')})")
    return d


def ts2d(ts):
    return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d") if ts else ""


def ts2m(ts):
    return datetime.fromtimestamp(int(ts)).strftime("%Y-%m") if ts else ""


def main():
    if not KEY:
        raise SystemExit("请先设置环境变量 WEREAD_API_KEY（微信读书 API Key）")

    overall = call("/readdata/detail", mode="overall")
    monthly = call("/readdata/detail", mode="monthly")
    shelf = call("/shelf/sync")

    # 逐年时长（readTimes 按年分桶，秒 → 小时）
    read_times = overall.get("readTimes", {})
    years = []
    for k in sorted(read_times.keys()):
        yr = datetime.fromtimestamp(int(k)).strftime("%Y")
        years.append({"y": yr, "h": round(read_times[k] / 3600, 1)})

    # 累计指标
    total_h = round(overall.get("totalReadTime", 0) / 3600, 1)
    read_days = overall.get("readDays", 0)
    regist = ts2d(overall.get("registTime", 0))

    # readStat → 读过 / 读完 / 阅读 / 笔记
    stat = {s.get("stat"): s.get("counts", "") for s in overall.get("readStat", [])}

    # 分类偏好 top8
    cats = []
    for c in overall.get("preferCategory", [])[:8]:
        cats.append({
            "name": c.get("categoryTitle", ""),
            "h": round(c.get("readingTime", 0) / 3600, 1),
            "c": c.get("readingCount", 0),
        })

    # 读完的书（finishReading=1，按完成时间倒序）
    books = shelf.get("books", [])
    done = sorted([b for b in books if b.get("finishReading") == 1],
                  key=lambda b: b.get("readUpdateTime", 0), reverse=True)
    done_books = [{"t": b.get("title", ""), "d": ts2m(b.get("readUpdateTime", 0))} for b in done]

    # 最近在读（未读完，按最近阅读倒序）
    reading = sorted([b for b in books if b.get("finishReading") != 1],
                     key=lambda b: b.get("readUpdateTime", 0), reverse=True)[:6]
    recent_books = [{"t": b.get("title", ""), "d": ts2d(b.get("readUpdateTime", 0))} for b in reading]

    # 本月
    monthly_min = round(monthly.get("totalReadTime", 0) / 60, 1)
    monthly_days = monthly.get("readDays", 0)
    monthly_stat = {s.get("stat"): s.get("counts", "") for s in monthly.get("readStat", [])}
    monthly_top = []
    for r in monthly.get("readLongest", [])[:3]:
        b = r.get("book") or {}
        al = r.get("albumInfo") or {}
        monthly_top.append(b.get("title") or al.get("name") or "")

    data = {
        "generated": datetime.now().strftime("%Y-%m-%d"),
        "regist": regist,
        "years": years,
        "total_h": total_h,
        "read_days": read_days,
        "stat": stat,
        "cats": cats,
        "done_books": done_books,
        "recent_books": recent_books,
        "monthly": {
            "min": monthly_min,
            "days": monthly_days,
            "stat": monthly_stat,
            "top": monthly_top,
        },
    }

    # 写数据快照（调试用，.gitignore 忽略）
    with open(os.path.join(HERE, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # 渲染 index.html
    with open(os.path.join(HERE, "template.html"), encoding="utf-8") as f:
        tpl = f.read()
    payload = json.dumps(data, ensure_ascii=False)
    if "__DATA_JSON__" not in tpl:
        raise RuntimeError("template.html 缺少 __DATA_JSON__ 占位符")
    html = tpl.replace("__DATA_JSON__", payload)
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    print(f"OK：总时长 {total_h}h，逐年 {len(years)} 年，读完 {len(done_books)} 本，"
          f"本月 {monthly_min} 分钟 / {monthly_days} 天")


if __name__ == "__main__":
    main()
