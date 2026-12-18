"""우리 가족 항공권 — 윈도우 프로그램 (tkinter)."""
from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
import webbrowser
from datetime import date, datetime, timedelta, timezone
from tkinter import messagebox, ttk

if __package__ in (None, ""):  # PyInstaller / 직접 실행
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import settings as st
from core.config import load_config
from core.dates import date_pairs
from core.serpapi import SerpError, parse_quotes, search_round_trip

KST = timezone(timedelta(hours=9))
WD = "월화수목금토일"
DEAL_BG = "#ffe3e3"


def won(n) -> str:
    return "-" if n is None else f"₩{int(n):,}"


def md(d: date) -> str:
    return f"{d.month}/{d.day}({WD[d.weekday()]})"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("우리 가족 항공권 (성인2·소아2 · 인천 출발 · 3박4일)")
        self.geometry("860x600")
        self.minsize(720, 480)
        self.cfg = load_config()
        self.settings = st.load_settings()
        self.routes_by_name = {r.name_ko: r for r in self.cfg.routes}
        self.data: dict | None = None
        self.rows: dict[str, dict] = {}

        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Treeview", rowheight=26)
        style.configure("Big.TLabel", font=("Malgun Gothic", 12, "bold"))

        bar = ttk.Frame(self, padding=(10, 8))
        bar.pack(fill="x")
        self.status = ttk.Label(bar, text="불러오는 중…")
        self.status.pack(side="left")
        ttk.Button(bar, text="설정", command=self.open_settings).pack(side="right")
        ttk.Button(bar, text="새로고침", command=self.refresh).pack(side="right", padx=6)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        nb.add(self._build_today(nb), text="  오늘의 특가  ")
        nb.add(self._build_manual(nb), text="  직접 조회  ")
        self.refresh()

    # ---------- 오늘의 특가 ----------
    def _build_today(self, parent) -> ttk.Frame:
        f = ttk.Frame(parent, padding=8)
        cols = ("route", "dates", "total", "change", "stops", "status")
        heads = ("노선", "출발 ~ 귀국", "가격", "평균 대비", "직항/경유", "상태")
        widths = (90, 170, 130, 90, 120, 120)
        self.tree = ttk.Treeview(f, columns=cols, show="headings", height=8, selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center")
        self.tree.tag_configure("deal", background=DEAL_BG)
        self.tree.pack(fill="x")
        self.tree.bind("<Double-1>", self._open_booking)
        self.tree.bind("<<TreeviewSelect>>", self._draw_trend)
        self.tree.bind("<Button-3>", self._site_menu)
        ttk.Label(f, text="더블클릭: 구글 플라이트 · 오른쪽 클릭: 트립닷컴/항공사. 선택하면 아래에 최근 30일 가격 추이가 보여요.").pack(anchor="w", pady=(6, 4))
        self.trend_title = ttk.Label(f, text="", style="Big.TLabel")
        self.trend_title.pack(anchor="w")
        self.canvas = tk.Canvas(f, height=200, background="white", highlightthickness=1, highlightbackground="#ddd")
        self.canvas.pack(fill="both", expand=True, pady=4)
        self.canvas.bind("<Configure>", self._draw_trend)
        return f

    def refresh(self) -> None:
        url = self.settings.get("pages_url", st.DEFAULT_PAGES_URL).rstrip("/") + "/data/latest.json"
        self.status.config(text="불러오는 중…")

        def work():
            data, offline = st.fetch_latest(url, st.settings_dir() / "cache.json")
            self.after(0, lambda: self._show(data, offline))

        threading.Thread(target=work, daemon=True).start()

    def _show(self, data: dict | None, offline: bool) -> None:
        self.data = data
        self.tree.delete(*self.tree.get_children())
        self.rows.clear()
        if not data:
            self.status.config(text="⚠ 데이터를 불러오지 못했어요 (인터넷 연결·설정의 주소 확인)")
            return
        upd = datetime.fromisoformat(data["updated_at"])
        text = f"갱신: {upd:%m/%d %H:%M}"
        if offline:
            text += "  · ⚠ 오프라인 (마지막으로 받은 결과)"
        if datetime.now(upd.tzinfo or KST) - upd > timedelta(hours=self.cfg.stale_hours):
            text += "  · ⚠ 데이터가 오래됐어요"
        self.status.config(text=text)
        for r in data.get("routes", []):
            dep, ret = date.fromisoformat(r["depart"]), date.fromisoformat(r["return"])
            if r.get("total_krw") is None:
                price = "데이터 없음"
            elif r.get("estimated"):
                price = f"{won(r['total_krw'])} (1인 추정)"
            else:
                price = f"{won(r['total_krw'])} (4인)"
            chg = "" if r.get("change_pct") is None else f"{r['change_pct']:+.1f}%"
            stops = "" if r.get("estimated") else ("직항" if r.get("stops") == 0 else f"경유 {r['stops']}회")
            if r.get("airline"):
                stops += f" · {r['airline']}"
            status = {"deal": "🔥 특가", "collecting": "기준 수집 중"}.get(r.get("status"), "")
            if r.get("stale_days"):
                status = (status + f" {r['stale_days']}일 전").strip()
            iid = self.tree.insert("", "end", values=(r["name"], f"{md(dep)} ~ {md(ret)}", price, chg, stops, status),
                                   tags=("deal",) if r.get("status") == "deal" else ())
            self.rows[iid] = r
        kids = self.tree.get_children()
        if kids:
            self.tree.selection_set(kids[0])

    def _open_booking(self, _e=None) -> None:
        sel = self.tree.selection()
        if sel and self.rows[sel[0]].get("booking_url", "").startswith("https://"):
            webbrowser.open(self.rows[sel[0]]["booking_url"])

    def _site_menu(self, e) -> None:
        iid = self.tree.identify_row(e.y)
        if not iid:
            return
        self.tree.selection_set(iid)
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="구글 플라이트", command=self._open_booking)
        for link in self.rows[iid].get("links") or []:
            if link["url"].startswith("https://"):
                menu.add_command(label=link["label"], command=lambda u=link["url"]: webbrowser.open(u))
        menu.tk_popup(e.x_root, e.y_root)

    def _draw_trend(self, _e=None) -> None:
        c = self.canvas
        c.delete("all")
        sel = self.tree.selection()
        if not sel:
            return
        r = self.rows[sel[0]]
        self.trend_title.config(text=f"{r['name']} — 최근 30일 4인 직항 가격")
        trend = r.get("trend") or []
        w, h = c.winfo_width(), c.winfo_height()
        if len(trend) < 2:
            c.create_text(w / 2, h / 2, text="기록이 쌓이는 중이에요", fill="#888")
            return
        vals = [t["total_krw"] for t in trend]
        lo, hi = min(vals), max(vals)
        span = (hi - lo) or 1
        pad = 40
        pts = []
        for i, v in enumerate(vals):
            x = pad + i * (w - 2 * pad) / (len(vals) - 1)
            y = h - pad / 2 - (v - lo) / span * (h - pad * 1.5)
            pts += [x, y]
        c.create_line(*pts, fill="#2563eb", width=2, smooth=False)
        c.create_text(pad, pad / 2, anchor="w", text=f"최고 {won(hi)}", fill="#666")
        c.create_text(pad, h - 8, anchor="w", text=f"최저 {won(lo)}", fill="#666")
        c.create_text(w - pad, h - 8, anchor="e", text=f"{trend[0]['date']} ~ {trend[-1]['date']}", fill="#999")

    # ---------- 직접 조회 ----------
    def _build_manual(self, parent) -> ttk.Frame:
        f = ttk.Frame(parent, padding=16)
        ttk.Label(f, text="노선").grid(row=0, column=0, sticky="w")
        self.m_route = ttk.Combobox(f, values=list(self.routes_by_name), state="readonly", width=14)
        self.m_route.current(0)
        self.m_route.grid(row=0, column=1, sticky="w", pady=4)

        ttk.Label(f, text="출발일 (목·토)").grid(row=1, column=0, sticky="w")
        self.pairs = date_pairs(datetime.now(KST).date(), self.cfg)
        self.m_date = ttk.Combobox(f, values=[md(p.depart) + f" {p.depart.year}" for p in self.pairs], state="readonly", width=18)
        self.m_date.current(0)
        self.m_date.grid(row=1, column=1, sticky="w", pady=4)
        self.m_ret = ttk.Label(f, text="")
        self.m_ret.grid(row=1, column=2, sticky="w", padx=10)
        self.m_date.bind("<<ComboboxSelected>>", lambda e: self._update_ret())
        self._update_ret()

        self.m_btn = ttk.Button(f, text="4인 가격 조회", command=self.manual_search)
        self.m_btn.grid(row=2, column=1, sticky="w", pady=10)
        self.m_quota = ttk.Label(f, text="")
        self.m_quota.grid(row=2, column=2, sticky="w", padx=10)
        self.m_result = ttk.Label(f, text="", style="Big.TLabel", justify="left")
        self.m_result.grid(row=3, column=0, columnspan=3, sticky="w", pady=8)
        self.m_book = ttk.Button(f, text="예약하러 가기", state="disabled", command=lambda: webbrowser.open(self.m_url))
        self.m_book.grid(row=4, column=1, sticky="w")
        self.m_url = ""
        self._update_quota()
        return f

    def _month(self) -> str:
        return datetime.now(KST).strftime("%Y-%m")

    def _update_ret(self) -> None:
        p = self.pairs[self.m_date.current()]
        self.m_ret.config(text=f"→ 귀국 {md(st.return_date(p.depart))}")

    def _update_quota(self) -> None:
        left = st.manual_remaining(self.settings, self._month(), self.cfg.manual_monthly_cap)
        self.m_quota.config(text=f"이번 달 남은 횟수 {left}/{self.cfg.manual_monthly_cap}")

    def manual_search(self) -> None:
        key = self.settings.get("serpapi_key", "").strip()
        if not key:
            messagebox.showinfo("설정 필요", "설정에서 SerpApi 키를 먼저 입력해주세요.")
            return self.open_settings()
        month = self._month()
        if st.manual_remaining(self.settings, month, self.cfg.manual_monthly_cap) <= 0:
            return messagebox.showwarning("한도 초과", "이번 달 직접 조회 횟수를 모두 썼어요.")
        if st.should_warn(self.settings, month, self.cfg.manual_warn_at) and not messagebox.askyesno(
                "확인", "이번 달 직접 조회를 40회 넘게 썼어요. 계속할까요?"):
            return
        route = self.routes_by_name[self.m_route.get()]
        pair = self.pairs[self.m_date.current()]
        self.m_btn.config(state="disabled")
        self.m_result.config(text="조회 중… (10~30초)")

        def work():
            try:
                q = parse_quotes(route.code, pair, search_round_trip(route, self.cfg.origin, pair, key))
                err = None
            except SerpError as e:
                q, err = None, str(e)
            self.after(0, lambda: self._manual_done(q, err))

        st.record_manual_use(self.settings, month)
        st.save_settings(self.settings)
        self._update_quota()
        threading.Thread(target=work, daemon=True).start()

    def _manual_done(self, q, err) -> None:
        self.m_btn.config(state="normal")
        if err or not q or not (q["direct"] or q["one_stop"]):
            self.m_result.config(text=f"결과를 받지 못했어요. {err or '해당 날짜에 항공편이 없어요.'}")
            self.m_book.config(state="disabled")
            return
        lines = []
        for label, k in (("직항", "direct"), ("1회 경유", "one_stop")):
            x = q[k]
            if x:
                lines.append(f"{label}: {won(x.total_krw)} (4인)  {x.airline}  {x.depart_time} → {x.arrive_time}")
        self.m_result.config(text="\n".join(lines))
        main = q["direct"] or q["one_stop"]
        self.m_url = main.booking_url
        self.m_book.config(state="normal" if self.m_url.startswith("https://") else "disabled")

    # ---------- 설정 ----------
    def open_settings(self) -> None:
        win = tk.Toplevel(self)
        win.title("설정")
        win.transient(self)
        win.resizable(False, False)
        frm = ttk.Frame(win, padding=14)
        frm.pack()
        ttk.Label(frm, text="SerpApi 키").grid(row=0, column=0, sticky="w")
        key = ttk.Entry(frm, width=48, show="•")
        key.insert(0, self.settings.get("serpapi_key", ""))
        key.grid(row=0, column=1, pady=4)
        ttk.Label(frm, text="결과 페이지 주소").grid(row=1, column=0, sticky="w")
        url = ttk.Entry(frm, width=48)
        url.insert(0, self.settings.get("pages_url", st.DEFAULT_PAGES_URL))
        url.grid(row=1, column=1, pady=4)
        ttk.Label(frm, text="키는 이 PC에만 저장돼요.", foreground="#777").grid(row=2, column=1, sticky="w")

        def save():
            self.settings["serpapi_key"] = key.get().strip()
            self.settings["pages_url"] = url.get().strip() or st.DEFAULT_PAGES_URL
            st.save_settings(self.settings)
            win.destroy()
            self.refresh()

        ttk.Button(frm, text="저장", command=save).grid(row=3, column=1, sticky="e", pady=(8, 0))


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
