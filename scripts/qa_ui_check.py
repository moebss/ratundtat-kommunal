#!/usr/bin/env python3
"""Repeatable headless browser QA & ergonomics verification for RatUndTat Kommunal.

Tests Desktop (1280x800) and Mobile (390x844) against a running server (--url):
  - Landing gate auth tabs (0 console/page errors, typography, contrast, mobile touch)
  - Aufgaben a-e from docs/ux-audit.md + click counts
  - All primary views (incl. #mode-radar) for console errors, page errors, horizontal overflow
  - Compatible with both `main` (.group-btn[data-mode='kontakte']) and Option A (#btnAccountPill -> kontakte)
  - Mobile 390x844 body.font-large (A+) toggle check
  - Ergonomics: total top-level nav count <= 6, body >= 16px, secondary >= 14px (desktop, mobile & landingGate),
    mobile touch targets >= 44px, WCAG AA contrast >= 4.5:1 (incl. cumulative ancestor opacity),
    status indicators not color-only (.hint-item, .cal-dot-*, .status-msg, pills).

Uses stable internal IDs, classes, and data-* attributes (R1-resilient).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright


VIEWPORTS = {
    "desktop": {"width": 1280, "height": 800},
    "mobile": {"width": 390, "height": 844},
}

# Each entry is (mode_name, list_of_selector_chains).
# The runner tries each chain in order so both `main` and Option A navigation work seamlessly.
ALL_MODES: list[tuple[str, list[list[str]]]] = [
    ("uebersicht", [[".group-btn[data-mode='uebersicht']"]]),
    (
        "radar",
        [
            ["#mode-uebersicht [data-switch-mode='radar']"],
            [".group-btn[data-mode='uebersicht']", "#mode-uebersicht [data-switch-mode='radar']"],
            ["[data-switch-mode='radar']"],
        ],
    ),
    ("antrag", [[".group-btn[data-mode='antrag']"]]),
    (
        "vorlage",
        [
            ["#mode-antrag [data-switch-mode='vorlage']"],
            [".group-btn[data-mode='antrag']", "#mode-antrag [data-switch-mode='vorlage']"],
        ],
    ),
    (
        "buerger",
        [
            ["#mode-vorlage [data-switch-mode='buerger']"],
            [".group-btn[data-mode='antrag']", "#mode-antrag [data-switch-mode='buerger']"],
        ],
    ),
    ("tracker", [[".group-btn[data-mode='tracker']"]]),
    ("kalender", [[".group-btn[data-mode='kalender']"]]),
    ("bibliothek", [[".group-btn[data-mode='bibliothek']"]]),
    (
        "kontakte",
        [
            [".group-btn[data-mode='kontakte']"],
            ["#btnAccountPill", "#mode-profil [data-switch-mode='kontakte']"],
            ["#btnAccountPill", "[data-switch-mode='kontakte']"],
        ],
    ),
    ("profil", [["#btnAccountPill"]]),
    (
        "settings",
        [
            ["#mode-profil [data-switch-mode='settings']"],
            ["#btnAccountPill", "#mode-profil [data-switch-mode='settings']"],
        ],
    ),
]


JS_METRICS_HELPER = r"""
(() => {
  const vw = window.innerWidth;
  const sw = document.documentElement.scrollWidth;
  const overflowPx = Math.max(0, Math.round((sw - vw) * 100) / 100);

  const isVisible = (el) => {
    if (!el) return false;
    let p = el;
    while (p && p.nodeType === 1) {
      const pst = getComputedStyle(p);
      if (pst.display === 'none' || pst.visibility === 'hidden' || parseFloat(pst.opacity) === 0) {
        return false;
      }
      if (p.tagName === 'DETAILS' && !p.open) {
        const directSummary = Array.from(p.children).find((c) => c.tagName === 'SUMMARY');
        if (!directSummary || (el !== directSummary && !directSummary.contains(el))) {
          return false;
        }
      }
      p = p.parentElement;
    }
    const r = el.getBoundingClientRect();
    return r.width > 0.5 && r.height > 0.5;
  };

  // Overflow offenders (excluding horizontally scrollable navbar-links / table containers if clipped by parent overflow)
  const overflowElements = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.right > vw + 1) {
      let p = el.parentElement;
      let insideScrollContainer = false;
      while (p && p !== document.body) {
        const pst = getComputedStyle(p);
        if (pst.overflowX === 'auto' || pst.overflowX === 'scroll' || pst.overflowX === 'hidden') {
          if (p.getBoundingClientRect().right <= vw + 1) {
            insideScrollContainer = true;
            break;
          }
        }
        p = p.parentElement;
      }
      if (!insideScrollContainer) {
        overflowElements.push({
          tag: el.tagName.toLowerCase(),
          id: el.id || '',
          cls: typeof el.className === 'string' ? el.className.trim().slice(0, 60) : '',
          right: Math.round(r.right * 100) / 100,
          width: Math.round(r.width * 100) / 100,
          overflowBy: Math.round((r.right - vw) * 100) / 100,
          text: (el.innerText || '').trim().slice(0, 40),
        });
      }
    }
  }
  overflowElements.sort((a, b) => b.overflowBy - a.overflowBy);

  // Body & typography sizes
  const bodyFs = parseFloat(getComputedStyle(document.body).fontSize);
  const smallTextSamples = [];
  const seenSmallKeys = new Set();
  for (const el of document.querySelectorAll('body *')) {
    if (!isVisible(el)) continue;
    let hasDirectText = false;
    for (const n of el.childNodes) {
      if (n.nodeType === 3 && n.textContent.trim().length > 0) {
        hasDirectText = true;
        break;
      }
    }
    if (!hasDirectText) continue;
    const st = getComputedStyle(el);
    const fs = parseFloat(st.fontSize);
    if (fs < 14) {
      const key = `${el.tagName.toLowerCase()}#${el.id}.${(typeof el.className === 'string' ? el.className.split(' ')[0] : '')}@${fs}`;
      if (!seenSmallKeys.has(key)) {
        seenSmallKeys.add(key);
        smallTextSamples.push({
          tag: el.tagName.toLowerCase(),
          id: el.id || '',
          cls: typeof el.className === 'string' ? el.className.trim().slice(0, 50) : '',
          fontSize: Math.round(fs * 100) / 100,
          text: el.textContent.trim().slice(0, 45),
        });
      }
    }
  }

  // Interactive touch targets
  const smallTouchTargets = [];
  for (const el of document.querySelectorAll('button, a, select, input:not([type="hidden"]), summary, [role="button"]')) {
    if (!isVisible(el)) continue;
    let targetEl = el;
    if (el.tagName === 'INPUT' && (el.type === 'checkbox' || el.type === 'radio')) {
      const lbl = el.closest('label');
      if (lbl && isVisible(lbl)) targetEl = lbl;
    }
    const r = targetEl.getBoundingClientRect();
    if (r.height < 43.5 || r.width < 43.5) {
      smallTouchTargets.push({
        tag: targetEl.tagName.toLowerCase(),
        id: targetEl.id || el.id || '',
        cls: typeof targetEl.className === 'string' ? targetEl.className.trim().slice(0, 50) : '',
        width: Math.round(r.width * 100) / 100,
        height: Math.round(r.height * 100) / 100,
        text: (targetEl.innerText || targetEl.getAttribute('aria-label') || el.getAttribute('placeholder') || '').trim().slice(0, 40),
      });
    }
  }

  // WCAG Contrast check on visible text elements (factoring cumulative element + ancestor opacity)
  const parseRgba = (str) => {
    const m = str && str.match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)/);
    if (!m) return null;
    return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] === undefined ? 1 : Number(m[4])];
  };
  const over = (top, bot) => {
    const a1 = top[3];
    const a2 = bot[3];
    const outA = a1 + a2 * (1 - a1);
    if (outA <= 0) return [0, 0, 0, 0];
    return [
      (top[0] * a1 + bot[0] * a2 * (1 - a1)) / outA,
      (top[1] * a1 + bot[1] * a2 * (1 - a1)) / outA,
      (top[2] * a1 + bot[2] * a2 * (1 - a1)) / outA,
      outA,
    ];
  };
  const computeEffectiveFgBg = (el, fgRaw) => {
    const stEl = getComputedStyle(el);
    const bgEl = parseRgba(stEl.backgroundColor) || [0, 0, 0, 0];
    const opRaw = parseFloat(stEl.opacity);
    const opEl = Number.isFinite(opRaw) ? opRaw : 1;

    let bgLayer = [bgEl[0], bgEl[1], bgEl[2], bgEl[3] * opEl];
    const fgOverElBg = over(fgRaw, bgEl);
    let fgLayer = [fgOverElBg[0], fgOverElBg[1], fgOverElBg[2], fgOverElBg[3] * opEl];
    let cumOpacity = opEl;

    let cur = el.parentElement;
    while (cur && cur.nodeType === 1) {
      const cst = getComputedStyle(cur);
      const cbg = parseRgba(cst.backgroundColor) || [0, 0, 0, 0];
      const copRaw = parseFloat(cst.opacity);
      const cop = Number.isFinite(copRaw) ? copRaw : 1;
      cumOpacity *= cop;

      const bgCombined = over(bgLayer, cbg);
      bgLayer = [bgCombined[0], bgCombined[1], bgCombined[2], bgCombined[3] * cop];

      const fgCombined = over(fgLayer, cbg);
      fgLayer = [fgCombined[0], fgCombined[1], fgCombined[2], fgCombined[3] * cop];

      cur = cur.parentElement;
    }

    const canvas = [244, 242, 236, 1]; // fallback --bg
    return {
      fg: over(fgLayer, canvas),
      bg: over(bgLayer, canvas),
      cumOpacity: Math.round(cumOpacity * 1000) / 1000,
    };
  };
  const lum = (rgb) => {
    const f = (v) => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2]);
  };
  const ratio = (c1, c2) => {
    const l1 = lum(c1), l2 = lum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };

  const contrastIssues = [];
  const seenContrast = new Set();
  let minContrast = 21;
  for (const el of document.querySelectorAll('body *')) {
    if (!isVisible(el)) continue;
    let hasDirectText = false;
    for (const n of el.childNodes) {
      if (n.nodeType === 3 && n.textContent.trim().length > 0) {
        hasDirectText = true;
        break;
      }
    }
    if (!hasDirectText) continue;
    const st = getComputedStyle(el);
    const fgRaw = parseRgba(st.color);
    if (!fgRaw) continue;
    const eff = computeEffectiveFgBg(el, fgRaw);
    const cr = ratio(eff.fg, eff.bg);
    if (cr < minContrast) minContrast = cr;
    const fs = parseFloat(st.fontSize);
    const fw = parseInt(st.fontWeight, 10) || 400;
    const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const threshold = isLarge ? 3.0 : 4.5;
    if (cr < threshold) {
      const key = `${el.tagName.toLowerCase()}#${el.id}.${(typeof el.className === 'string' ? el.className.split(' ')[0] : '')}@${Math.round(cr * 10)}`;
      if (!seenContrast.has(key)) {
        seenContrast.add(key);
        contrastIssues.push({
          tag: el.tagName.toLowerCase(),
          id: el.id || '',
          cls: typeof el.className === 'string' ? el.className.trim().slice(0, 45) : '',
          contrast: Math.round(cr * 100) / 100,
          threshold,
          opacity: eff.cumOpacity,
          color: st.color,
          text: el.textContent.trim().slice(0, 40),
        });
      }
    }
  }
  contrastIssues.sort((a, b) => a.contrast - b.contrast);

  // Nav count: visible .navbar-links .group-btn + visible #btnAccountPill
  const navGroupButtons = Array.from(document.querySelectorAll('.navbar-links .group-btn')).filter(isVisible);
  const accountPill = document.querySelector('#btnAccountPill');
  const accountPillVisible = !!(accountPill && isVisible(accountPill));
  const navTopLevelEls = accountPillVisible ? [...navGroupButtons, accountPill] : navGroupButtons;

  // Stronger status_not_color_only check
  const beforeContentText = (el) => {
    if (!el) return '';
    const raw = (getComputedStyle(el, '::before').content || '').trim();
    if (!raw || raw === 'none' || raw === 'normal') return '';
    return raw.replace(/^["']|["']$/g, '').trim();
  };

  const colorOnlyStatus = [];
  const statusCheckDetails = {};

  // 1) Pills: .votum-pill, .no-badge, .open-pill, .cite-pill
  const statusPills = Array.from(document.querySelectorAll('.votum-pill, .no-badge, .open-pill, .cite-pill')).filter(isVisible);
  for (const p of statusPills) {
    const hasText = (p.innerText || '').trim().length > 0 || beforeContentText(p).length > 0;
    if (!hasText) {
      colorOnlyStatus.push(`pill:${p.className}`);
    }
  }
  statusCheckDetails.pills_checked = statusPills.length;

  // 2) .hint-item.is-warn / .hint-item.is-danger
  const hintItems = Array.from(document.querySelectorAll('.hint-item.is-warn, .hint-item.is-danger')).filter(isVisible);
  for (const h of hintItems) {
    const st = getComputedStyle(h);
    const hasMarker =
      beforeContentText(h).length > 0 ||
      beforeContentText(h.firstElementChild).length > 0 ||
      st.borderStyle !== 'solid' ||
      /^[⚠⛔✓✕ℹ!]/u.test((h.innerText || '').trim());
    if (!hasMarker) {
      colorOnlyStatus.push(`hint-item:${h.className}`);
    }
  }
  statusCheckDetails.hint_items_checked = hintItems.length;

  // 3) .cal-dot-session vs .cal-dot-deadline
  const dotSession = Array.from(document.querySelectorAll('.cal-dot-session')).find(isVisible);
  const dotDeadline = Array.from(document.querySelectorAll('.cal-dot-deadline')).find(isVisible);
  if (dotSession && dotDeadline) {
    const s1 = getComputedStyle(dotSession);
    const s2 = getComputedStyle(dotDeadline);
    const sameText =
      (dotSession.innerText || '').trim() === '' &&
      (dotDeadline.innerText || '').trim() === '' &&
      beforeContentText(dotSession) === '' &&
      beforeContentText(dotDeadline) === '';
    const sameShape =
      s1.borderRadius === s2.borderRadius &&
      s1.transform === s2.transform &&
      s1.clipPath === s2.clipPath &&
      s1.borderStyle === s2.borderStyle;
    statusCheckDetails.cal_dots = {
      session: { borderRadius: s1.borderRadius, transform: s1.transform },
      deadline: { borderRadius: s2.borderRadius, transform: s2.transform },
    };
    if (sameText && sameShape) {
      colorOnlyStatus.push('cal-dot-session vs cal-dot-deadline (identical shape, color-only)');
    }
  }

  // 4) .status-msg vs .status-msg.error (CSS rule probe, cleaned up immediately)
  if (document.querySelector('.status-msg')) {
    const pOk = document.createElement('div');
    const pErr = document.createElement('div');
    pOk.className = 'status-msg';
    pErr.className = 'status-msg error';
    pOk.style.cssText = 'position:fixed;left:-9999px;top:-9999px;visibility:hidden;';
    pErr.style.cssText = 'position:fixed;left:-9999px;top:-9999px;visibility:hidden;';
    pOk.textContent = 'Hinweis';
    pErr.textContent = 'Hinweis';
    document.body.appendChild(pOk);
    document.body.appendChild(pErr);
    try {
      const bOk = beforeContentText(pOk);
      const bErr = beforeContentText(pErr);
      const stOk = getComputedStyle(pOk);
      const stErr = getComputedStyle(pErr);
      const differsNonColor =
        bOk !== bErr ||
        (bOk.length > 0 && bErr.length > 0) ||
        stOk.borderStyle !== stErr.borderStyle ||
        stOk.borderLeftWidth !== stErr.borderLeftWidth;
      statusCheckDetails.status_msg = {
        okBefore: bOk,
        errBefore: bErr,
        okBorderLeft: stOk.borderLeftWidth,
        errBorderLeft: stErr.borderLeftWidth,
      };
      if (!differsNonColor) {
        colorOnlyStatus.push('status-msg vs status-msg.error (no ::before icon or border differentiation)');
      }
    } finally {
      pOk.remove();
      pErr.remove();
    }
  }

  return {
    innerWidth: vw,
    scrollWidth: sw,
    overflowPx,
    overflowElements: overflowElements.slice(0, 15),
    bodyFontSize: Math.round(bodyFs * 100) / 100,
    smallTextCount: smallTextSamples.length,
    smallTextSamples: smallTextSamples.slice(0, 60),
    smallTouchTargetCount: smallTouchTargets.length,
    smallTouchTargets: smallTouchTargets.slice(0, 60),
    minContrast: Math.round(minContrast * 100) / 100,
    contrastIssues: contrastIssues.slice(0, 40),
    navGroupCount: navGroupButtons.length,
    hasAccountPillNav: accountPillVisible,
    navTopLevelCount: navTopLevelEls.length,
    navLabels: navTopLevelEls.map((b) => (b.innerText || '').trim()),
    statusPillCount: statusPills.length,
    colorOnlyStatus,
    statusCheckDetails,
    hasSkipLink: !!document.querySelector('a.skip-link'),
  };
})()
"""


def sanitize_proxy_for_local(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if host in {"127.0.0.1", "localhost", "::1"}:
        for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
            os.environ.pop(k, None)
        os.environ["NO_PROXY"] = "127.0.0.1,localhost"


def launch_browser(p: Any, channel: str) -> Browser:
    if channel != "auto":
        return p.chromium.launch(channel=None if channel == "chromium" else channel, headless=True)
    # Auto-detect: try bundled chromium first, then msedge, then chrome
    for ch in (None, "msedge", "chrome"):
        try:
            return p.chromium.launch(channel=ch, headless=True)
        except Exception:
            continue
    raise RuntimeError("No usable Chromium/Edge/Chrome browser found for Playwright.")


def attach_error_listeners(page: Page, bucket: list[str]) -> None:
    page.on("console", lambda msg: bucket.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda err: bucket.append(f"pageerror: {err}"))


def enter_guest_demo(page: Page, base_url: str, close_tutorial: bool = True) -> int:
    """Load landing gate, click Demo CTA, optionally close tutorial. Returns clicks spent."""
    page.goto(base_url, wait_until="domcontentloaded")
    page.locator("#landingGate").wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(400)
    clicks = 0
    page.locator("#btnEnterGuestDemo").click()
    clicks += 1
    page.locator("#appShell").wait_for(state="visible", timeout=10000)
    # Tutorial may pop up asynchronously after seed-showcase
    page.wait_for_timeout(700)
    if close_tutorial and page.locator("#tutorialOverlay").is_visible():
        page.locator("#btnCloseTutorial").click()
        clicks += 1
        page.locator("#tutorialOverlay").wait_for(state="hidden", timeout=5000)
    return clicks


def navigate_to_mode(page: Page, mode_name: str, selector_chains: list[list[str]]) -> tuple[bool, str]:
    """Try each selector chain until #mode-{mode_name} becomes visible."""
    tried: list[str] = []
    for chain in selector_chains:
        chain_desc = " -> ".join(chain)
        first_loc = page.locator(chain[0]).first
        if first_loc.count() == 0 or not first_loc.is_visible():
            tried.append(chain_desc)
            continue
        ok = True
        for sel in chain:
            loc = page.locator(sel).first
            if loc.count() == 0:
                ok = False
                break
            loc.scroll_into_view_if_needed()
            if not loc.is_visible():
                ok = False
                break
            loc.click()
            page.wait_for_timeout(150)
        if ok:
            page.locator(f"#mode-{mode_name}").wait_for(state="visible", timeout=5000)
            page.wait_for_timeout(300)
            return True, chain_desc
        tried.append(chain_desc)
    return False, f"No matching visible selector chain for {mode_name}: {tried}"


def check_landing_gate(browser: Browser, base_url: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    for vp_name, vp in VIEWPORTS.items():
        ctx = browser.new_context(viewport=vp)
        page = ctx.new_page()
        errs: list[str] = []
        attach_error_listeners(page, errs)
        page.goto(base_url, wait_until="domcontentloaded")
        page.locator("#landingGate").wait_for(state="visible", timeout=10000)
        page.wait_for_timeout(400)
        # Click auth tabs to detect UX-03-style runtime TypeErrors
        for tab_sel in ("#tabGateRegister", "#tabGateJoin", "#tabGateLogin"):
            loc = page.locator(tab_sel)
            if loc.count() > 0 and loc.is_visible():
                loc.click()
                page.wait_for_timeout(150)
        metrics = page.evaluate(JS_METRICS_HELPER)
        res[vp_name] = {
            "console_errors": errs,
            "overflow_px": metrics["overflowPx"],
            "overflow_elements": metrics["overflowElements"],
            "body_font_size": metrics["bodyFontSize"],
            "small_text_count": metrics["smallTextCount"],
            "small_text_samples": metrics["smallTextSamples"],
            "small_touch_target_count": metrics["smallTouchTargetCount"] if vp_name == "mobile" else None,
            "small_touch_targets": metrics["smallTouchTargets"] if vp_name == "mobile" else None,
            "min_contrast": metrics["minContrast"],
            "contrast_issues": metrics["contrastIssues"],
            "color_only_status": metrics["colorOnlyStatus"],
            "status_check_details": metrics["statusCheckDetails"],
        }
        ctx.close()
    return res


def check_font_large_mobile(browser: Browser, base_url: str) -> dict[str, Any]:
    """Toggle #btnFontScaleQuick at 390x844, verify body.font-large & >=18px & 0px overflow, then restore."""
    ctx = browser.new_context(viewport=VIEWPORTS["mobile"])
    page = ctx.new_page()
    errs: list[str] = []
    attach_error_listeners(page, errs)
    try:
        enter_guest_demo(page, base_url, close_tutorial=True)
        btn = page.locator("#btnFontScaleQuick")
        if btn.count() == 0 or not btn.is_visible():
            return {"passed": False, "error": "#btnFontScaleQuick not visible", "console_errors": errs}

        before_state = page.evaluate(
            "() => ({ hasClass: document.body.classList.contains('font-large'), "
            "bodyFontSize: parseFloat(getComputedStyle(document.body).fontSize) })"
        )
        if before_state["hasClass"]:
            btn.click()
            page.wait_for_timeout(150)

        btn.click()
        page.wait_for_timeout(200)
        large_state = page.evaluate(
            "() => ({ "
            "hasClass: document.body.classList.contains('font-large'), "
            "ariaPressed: document.querySelector('#btnFontScaleQuick')?.getAttribute('aria-pressed'), "
            "bodyFontSize: Math.round(parseFloat(getComputedStyle(document.body).fontSize) * 100) / 100, "
            "innerWidth: window.innerWidth, "
            "scrollWidth: document.documentElement.scrollWidth, "
            "overflowPx: Math.max(0, Math.round((document.documentElement.scrollWidth - window.innerWidth) * 100) / 100) "
            "})"
        )

        # Toggle back off so subsequent state stays clean
        btn.click()
        page.wait_for_timeout(150)
        restored_state = page.evaluate(
            "() => ({ hasClass: document.body.classList.contains('font-large'), "
            "bodyFontSize: Math.round(parseFloat(getComputedStyle(document.body).fontSize) * 100) / 100 })"
        )

        passed = (
            large_state["hasClass"] is True
            and large_state["bodyFontSize"] >= 18.0
            and large_state["overflowPx"] == 0
            and restored_state["hasClass"] is False
            and len(errs) == 0
        )
        return {
            "passed": passed,
            "initial_body_font_size": before_state["bodyFontSize"],
            "large_state": large_state,
            "restored_state": restored_state,
            "console_errors": errs,
        }
    finally:
        ctx.close()


def run_task_a(browser: Browser, base_url: str) -> dict[str, Any]:
    """Aufgabe a: Ersteinrichtung -> erster Antragsentwurf (Desktop 1280x800)."""
    ctx = browser.new_context(viewport=VIEWPORTS["desktop"])
    page = ctx.new_page()
    errs: list[str] = []
    attach_error_listeners(page, errs)
    try:
        landing_clicks = enter_guest_demo(page, base_url, close_tutorial=True)
        setup_initially_open = page.locator("#quickSetupDetails").evaluate("el => !!el.open")
        clicks_from_overview = 0
        page.locator("#btnQuickFocusTopic").click()
        clicks_from_overview += 1
        page.locator("#mode-antrag").wait_for(state="visible", timeout=5000)

        visible_inputs = page.locator("#mode-antrag .panel-input input:visible, #mode-antrag .panel-input textarea:visible, #mode-antrag .panel-input select:visible").count()
        page.locator("#topicInput").fill("Tempo 30 vor der Grundschule")
        page.locator("#contextInput").fill("Morgens zwischen 07:30 und 08:15 Uhr kommt es zu gefährlichen Situationen durch Elterntaxis.")
        page.locator("#btnGenerate").click()
        clicks_from_overview += 1

        page.locator("#resultContainer").wait_for(state="visible", timeout=20000)
        ideas_count = page.locator("#ideasGrid > *").count()
        doc_len = len(page.locator("#docViewer").inner_text().strip())
        engine_badge = page.locator("#engineBadge").inner_text().strip()
        full_output_text = page.locator("#resultContainer").inner_text()
        has_jargon_deterministisch = "deterministisch" in full_output_text.lower()
        has_q1_or_offen = ("[Q" in full_output_text) or ("[OFFEN]" in full_output_text)
        overflow_px = page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")

        return {
            "passed": ideas_count >= 1 and doc_len > 100 and len(errs) == 0,
            "clicks_from_overview": clicks_from_overview,
            "clicks_from_landing": landing_clicks + clicks_from_overview,
            "visible_input_fields": visible_inputs,
            "setup_initially_open": setup_initially_open,
            "ideas_count": ideas_count,
            "doc_text_length": doc_len,
            "engine_badge": engine_badge,
            "has_q_or_offen_markers": has_q1_or_offen,
            "has_jargon_deterministisch": has_jargon_deterministisch,
            "overflow_px": overflow_px,
            "console_errors": errs,
        }
    finally:
        ctx.close()


def run_task_b(browser: Browser, base_url: str) -> dict[str, Any]:
    """Aufgabe b: Verwaltungsvorlage pruefen -> Aenderungsantrag (Desktop 1280x800)."""
    ctx = browser.new_context(viewport=VIEWPORTS["desktop"])
    page = ctx.new_page()
    errs: list[str] = []
    attach_error_listeners(page, errs)
    try:
        enter_guest_demo(page, base_url, close_tutorial=True)
        clicks_from_overview = 0
        page.locator(".quick-task-card[data-switch-mode='vorlage']").click()
        clicks_from_overview += 1
        page.locator("#mode-vorlage").wait_for(state="visible", timeout=5000)

        visible_inputs = page.locator("#mode-vorlage .panel-input input:visible, #mode-vorlage .panel-input textarea:visible, #mode-vorlage .panel-input select:visible").count()
        page.locator("#vorlageTitleInput").fill("Neubau Kita Süd")
        page.locator("#vorlageRefInput").fill("DS 0312/2026")
        page.locator("#vorlageTextInput").fill(
            "Beschlussvorschlag: Der Rat beschließt den Neubau der 4-gruppigen Kita Süd. "
            "Finanzielle Auswirkungen: Gesamtkosten 2.450.000 EUR im Produktkonto 36.01.02 (Haushalt 2026), "
            "jährliche Folgekosten 320.000 EUR. Vergabe soll bis 15.08.2026 ohne erneute Ausschreibung erfolgen."
        )
        page.locator("#btnAnalyzeVorlage").click()
        clicks_from_overview += 1

        page.locator("#vorlageResult").wait_for(state="visible", timeout=20000)
        questions_count = page.locator("#vorlageQuestions li").count()
        finances_text = page.locator("#vorlageFinances").inner_text().strip()
        amendment_len = len(page.locator("#vorlageAmendmentViewer").inner_text().strip())
        header_text = page.locator("#vorlageHeaderCard").inner_text().strip()
        mode_text = page.locator("#mode-vorlage").inner_text()
        has_review_notice = ("vor der einreichung" in mode_text.lower()) or ("prüfen" in mode_text.lower() and "entwurf" in mode_text.lower())
        has_stale_text = "ideen & anträge" in mode_text.lower()
        overflow_px = page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")

        return {
            "passed": questions_count >= 3 and amendment_len > 80 and len(errs) == 0,
            "clicks_from_overview": clicks_from_overview,
            "clicks_via_nav": clicks_from_overview + 1,
            "visible_input_fields": visible_inputs,
            "questions_count": questions_count,
            "finances_found": len(finances_text) > 10,
            "amendment_length": amendment_len,
            "header_summary": header_text.replace("\n", " | ")[:140],
            "has_review_notice": has_review_notice,
            "has_stale_ideen_und_antraege_text": has_stale_text,
            "overflow_px": overflow_px,
            "console_errors": errs,
        }
    finally:
        ctx.close()


def run_task_c(browser: Browser, base_url: str) -> dict[str, Any]:
    """Aufgabe c: Mobil (390x844) TOP-Votum finden & Ergebnis speichern."""
    ctx = browser.new_context(viewport=VIEWPORTS["mobile"])
    page = ctx.new_page()
    errs: list[str] = []
    attach_error_listeners(page, errs)
    try:
        enter_guest_demo(page, base_url, close_tutorial=True)
        page.wait_for_timeout(500)

        clicks_from_overview = 0
        rs_btn = page.locator("#weeklyOverviewBody [data-week-ratssaal]").first
        via_calendar = False
        if rs_btn.count() == 0 or not rs_btn.is_visible():
            via_calendar = True
            page.locator(".group-btn[data-mode='kalender']").click()
            clicks_from_overview += 1
            page.locator("#mode-kalender").wait_for(state="visible", timeout=5000)
            page.wait_for_timeout(500)
            rs_btn = page.locator("#calSessionList [data-ratssaal]").first

        if rs_btn.count() == 0:
            return {
                "passed": False,
                "error": "No session with Im Ratssaal button found",
                "console_errors": errs,
            }

        rs_btn_box = rs_btn.bounding_box()
        rs_btn.click()
        clicks_from_overview += 1
        page.locator("#ratssaalOverlay").wait_for(state="visible", timeout=5000)
        page.wait_for_timeout(250)

        modal_geom = page.evaluate("""() => {
            const vw = window.innerWidth;
            const modal = document.querySelector('#ratssaalOverlay .tutorial-modal');
            const foot = document.querySelector('#ratssaalOverlay .tutorial-modal-foot');
            const mr = modal ? modal.getBoundingClientRect() : null;
            const fr = foot ? foot.getBoundingClientRect() : null;
            const footBtns = Array.from(document.querySelectorAll('#ratssaalOverlay .tutorial-modal-foot button')).map(b => {
                const br = b.getBoundingClientRect();
                return { id: b.id, text: b.innerText.trim(), w: Math.round(br.width*10)/10, h: Math.round(br.height*10)/10, right: Math.round(br.right*10)/10 };
            });
            return {
                vw,
                scrollWidth: document.documentElement.scrollWidth,
                modalWidth: mr ? Math.round(mr.width*10)/10 : null,
                modalRight: mr ? Math.round(mr.right*10)/10 : null,
                footRight: fr ? Math.round(fr.right*10)/10 : null,
                footOverflowPx: fr ? Math.max(0, Math.round((fr.right - vw)*10)/10) : 0,
                footBtns,
            };
        }""")

        cards_count = page.locator("#ratssaalBody .ratssaal-card").count()
        votum_pills = page.locator("#ratssaalBody .votum-pill").all_inner_texts()
        sel = page.locator("#ratssaalBody select[data-rs-result='0']")
        original_val = sel.input_value() if sel.count() > 0 else ""
        target_val = "Beschlossen" if original_val != "Beschlossen" else "Vertagt"

        if sel.count() > 0:
            sel.select_option(target_val)
            clicks_from_overview += 1
        page.locator("#btnRatssaalSaveResults").click()
        clicks_from_overview += 1
        page.locator("#ratssaalOverlay").wait_for(state="hidden", timeout=8000)
        page.wait_for_timeout(350)

        toast_loc = page.locator("#globalToastBanner")
        toast_visible = toast_loc.count() > 0 and toast_loc.is_visible()
        toast_text = toast_loc.inner_text().strip() if toast_visible else ""

        reopen_btn = (
            page.locator("#calSessionList [data-ratssaal]").first
            if via_calendar
            else page.locator("#weeklyOverviewBody [data-week-ratssaal]").first
        )
        persisted = False
        reopened_val = ""
        escape_closes = False
        if reopen_btn.count() > 0:
            reopen_btn.click()
            page.locator("#ratssaalOverlay").wait_for(state="visible", timeout=5000)
            reopened_val = page.locator("#ratssaalBody select[data-rs-result='0']").input_value()
            persisted = reopened_val == target_val
            if original_val != target_val:
                page.locator("#ratssaalBody select[data-rs-result='0']").select_option(original_val)
                page.locator("#btnRatssaalSaveResults").click()
                page.locator("#ratssaalOverlay").wait_for(state="hidden", timeout=8000)
                reopen_btn.click()
                page.locator("#ratssaalOverlay").wait_for(state="visible", timeout=5000)
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            escape_closes = not page.locator("#ratssaalOverlay").is_visible()
            if not escape_closes and page.locator("#btnCloseRatssaal").is_visible():
                page.locator("#btnCloseRatssaal").click()

        return {
            "passed": cards_count >= 1 and persisted and len(errs) == 0,
            "via_calendar_fallback": via_calendar,
            "clicks_from_overview": clicks_from_overview,
            "open_button_rect": {k: round(rs_btn_box[k], 1) for k in ("width", "height")} if rs_btn_box else None,
            "cards_count": cards_count,
            "votum_pills": votum_pills,
            "modal_geometry_390px": modal_geom,
            "toast_visible": toast_visible,
            "toast_text": toast_text,
            "persisted_on_reopen": persisted,
            "saved_value": target_val,
            "reopened_value": reopened_val,
            "escape_closes_modal": escape_closes,
            "console_errors": errs,
        }
    finally:
        ctx.close()


def run_task_d(browser: Browser, base_url: str) -> dict[str, Any]:
    """Aufgabe d: Antragsfrist fuer eine Sitzung pruefen (Desktop 1280x800)."""
    ctx = browser.new_context(viewport=VIEWPORTS["desktop"])
    page = ctx.new_page()
    errs: list[str] = []
    attach_error_listeners(page, errs)
    try:
        enter_guest_demo(page, base_url, close_tutorial=True)
        page.wait_for_timeout(400)
        overview_text = page.locator("#weeklyOverviewBody").inner_text()
        visible_on_overview = ("frist" in overview_text.lower()) or ("antragsfrist" in overview_text.lower())

        page.locator(".group-btn[data-mode='kalender']").click()
        page.locator("#mode-kalender").wait_for(state="visible", timeout=5000)
        page.wait_for_timeout(400)
        cal_text = page.locator("#mode-kalender").inner_text()
        deadline_pills = page.locator("#calMonthGrid .cal-pill-deadline").count()
        visible_on_calendar = ("antragsfrist" in cal_text.lower()) or ("frist war" in cal_text.lower()) or deadline_pills > 0

        page.locator("#btnAccountPill").click()
        page.locator("#mode-profil").wait_for(state="visible", timeout=5000)
        calc_input = page.locator("#calcSessionDate")
        calc_details = calc_input.locator("xpath=ancestor::details")
        if calc_details.count() > 0:
            calc_details.evaluate("el => el.open = true")
        calc_input.fill("2026-12-30")
        calc_input.dispatch_event("change")
        page.wait_for_timeout(150)
        calc_result = page.locator("#calcDeadlineResult").inner_text().strip()
        calc_works = "2026" in calc_result or "16.12" in calc_result or (len(calc_result) > 10 and "bitte" not in calc_result.lower())

        return {
            "passed": (visible_on_overview or visible_on_calendar) and len(errs) == 0,
            "clicks_from_overview": 0 if visible_on_overview else 1,
            "clicks_via_calendar": 1,
            "deadline_visible_on_overview": visible_on_overview,
            "deadline_visible_on_calendar": visible_on_calendar,
            "calendar_deadline_pills": deadline_pills,
            "deadline_calculator_works": calc_works,
            "deadline_calculator_output": calc_result[:100],
            "console_errors": errs,
        }
    finally:
        ctx.close()


def run_task_e(browser: Browser, base_url: str) -> dict[str, Any]:
    """Aufgabe e: Amtsuebergabe vorbereiten (Desktop 1280x800)."""
    ctx = browser.new_context(viewport=VIEWPORTS["desktop"])
    page = ctx.new_page()
    errs: list[str] = []
    attach_error_listeners(page, errs)
    try:
        enter_guest_demo(page, base_url, close_tutorial=True)
        clicks_from_overview = 0
        page.locator("#btnAccountPill").click()
        clicks_from_overview += 1
        page.locator("#mode-profil").wait_for(state="visible", timeout=5000)

        handover_link = page.locator("a[href='/api/backup/handover.zip']")
        handover_visible = handover_link.is_visible()
        tech_link = page.locator("a[href='/api/backup/zip']")
        tech_details = tech_link.locator("xpath=ancestor::details")
        tech_collapsed = (
            tech_details.count() > 0 and not tech_details.evaluate("el => !!el.open")
        )

        resp = page.request.get(f"{base_url.rstrip('/')}/api/backup/handover.zip")
        body = resp.body()
        zip_valid = resp.status == 200 and body[:2] == b"PK" and len(body) > 100
        clicks_from_overview += 1

        return {
            "passed": handover_visible and zip_valid and len(errs) == 0,
            "clicks_from_overview": clicks_from_overview,
            "handover_link_visible": handover_visible,
            "handover_zip_status": resp.status,
            "handover_zip_bytes": len(body),
            "handover_zip_valid": zip_valid,
            "tech_backup_collapsed_in_details": tech_collapsed,
            "console_errors": errs,
        }
    finally:
        ctx.close()


def sweep_all_views(browser: Browser, base_url: str) -> dict[str, Any]:
    """Sweep every mode (incl. radar & Option-A/main kontakte) at Desktop 1280x800 and Mobile 390x844."""
    results: dict[str, Any] = {}
    for vp_name, vp in VIEWPORTS.items():
        ctx = browser.new_context(viewport=vp)
        page = ctx.new_page()
        errs: list[str] = []
        attach_error_listeners(page, errs)
        enter_guest_demo(page, base_url, close_tutorial=True)

        view_metrics: dict[str, Any] = {}
        for mode_name, selector_chains in ALL_MODES:
            err_before = len(errs)
            ok, used_or_err = navigate_to_mode(page, mode_name, selector_chains)
            if not ok:
                view_metrics[mode_name] = {"error": used_or_err}
                continue

            # On uebersicht, temporarily toggle a task to .is-done if none exists so opacity contrast is checked live
            toggled_done_probe = False
            if mode_name == "uebersicht" and page.locator("#homeTasksList .task-item-row.is-done").count() == 0:
                first_cb = page.locator("#homeTasksList [data-task-toggle]").first
                if first_cb.count() > 0 and first_cb.is_visible():
                    first_cb.click()
                    page.locator("#homeTasksList .task-item-row.is-done").first.wait_for(state="visible", timeout=4000)
                    toggled_done_probe = True

            try:
                m = page.evaluate(JS_METRICS_HELPER)
            finally:
                if toggled_done_probe:
                    done_cb = page.locator("#homeTasksList .task-item-row.is-done [data-task-toggle]").first
                    if done_cb.count() > 0:
                        done_cb.click()
                        page.wait_for_timeout(300)

            m["navigated_via"] = used_or_err
            m["new_console_errors"] = errs[err_before:]
            view_metrics[mode_name] = m

        results[vp_name] = {
            "total_console_errors": errs,
            "views": view_metrics,
        }
        ctx.close()
    return results


def summarize_and_evaluate(report: dict[str, Any]) -> dict[str, Any]:
    tasks = report["tasks"]
    sweep = report["sweep"]
    landing = report["landing_gate"]
    font_large_mobile = report.get("font_large_mobile", {})

    total_console_errors: list[str] = []
    for vp_name in ("desktop", "mobile"):
        total_console_errors.extend(landing[vp_name]["console_errors"])
        total_console_errors.extend(sweep[vp_name]["total_console_errors"])
    for tdata in tasks.values():
        total_console_errors.extend(tdata.get("console_errors", []))
    total_console_errors.extend(font_large_mobile.get("console_errors", []))

    sweep_view_errors = [
        f"{vp}:{view}: {v['error']}"
        for vp in ("desktop", "mobile")
        for view, v in sweep[vp]["views"].items()
        if isinstance(v, dict) and v.get("error")
    ]

    max_overflow_mobile = max(
        [landing["mobile"]["overflow_px"]]
        + [v.get("overflowPx", 0) for v in sweep["mobile"]["views"].values() if isinstance(v, dict)]
        + [tasks["c"].get("modal_geometry_390px", {}).get("footOverflowPx", 0)]
        + [font_large_mobile.get("large_state", {}).get("overflowPx", 0)]
    )
    max_overflow_desktop = max(
        [landing["desktop"]["overflow_px"]]
        + [v.get("overflowPx", 0) for v in sweep["desktop"]["views"].values() if isinstance(v, dict)]
    )

    body_fonts = {
        "desktop": sweep["desktop"]["views"].get("uebersicht", {}).get("bodyFontSize"),
        "mobile": sweep["mobile"]["views"].get("uebersicht", {}).get("bodyFontSize"),
        "landing_desktop": landing["desktop"].get("body_font_size"),
        "landing_mobile": landing["mobile"].get("body_font_size"),
    }
    all_body_font_values = (
        [landing[vp].get("body_font_size") for vp in ("desktop", "mobile")]
        + [
            v.get("bodyFontSize")
            for vp in ("desktop", "mobile")
            for v in sweep[vp]["views"].values()
            if isinstance(v, dict) and not v.get("error")
        ]
    )

    ueb_desktop = sweep["desktop"]["views"].get("uebersicht", {})
    nav_count = ueb_desktop.get("navTopLevelCount")
    nav_group_count = ueb_desktop.get("navGroupCount")

    min_contrast = min(
        [landing[vp].get("min_contrast", 21) for vp in ("desktop", "mobile")]
        + [
            v.get("minContrast", 21)
            for vp in ("desktop", "mobile")
            for v in sweep[vp]["views"].values()
            if isinstance(v, dict) and not v.get("error")
        ]
    )

    all_contrast_issues = [
        {"viewport": vp, "view": "landing_gate", **issue}
        for vp in ("desktop", "mobile")
        for issue in landing[vp].get("contrast_issues", [])
    ] + [
        {"viewport": vp, "view": view, **issue}
        for vp in ("desktop", "mobile")
        for view, v in sweep[vp]["views"].items()
        if isinstance(v, dict)
        for issue in v.get("contrastIssues", [])
    ]

    mobile_touch_violations: dict[str, Any] = {}
    if (landing["mobile"].get("small_touch_target_count") or 0) > 0:
        mobile_touch_violations["landing_gate"] = landing["mobile"].get("small_touch_targets", [])
    for view, v in sweep["mobile"]["views"].items():
        if isinstance(v, dict) and v.get("smallTouchTargetCount", 0) > 0:
            mobile_touch_violations[view] = v.get("smallTouchTargets", [])

    small_text_views: dict[str, Any] = {}
    for vp in ("desktop", "mobile"):
        if (landing[vp].get("small_text_count") or 0) > 0:
            small_text_views[f"landing_gate:{vp}"] = landing[vp].get("small_text_samples", [])
        for view, v in sweep[vp]["views"].items():
            if isinstance(v, dict) and v.get("smallTextCount", 0) > 0:
                small_text_views[f"{vp}:{view}"] = v.get("smallTextSamples", [])

    all_color_only_status = [
        {"viewport": vp, "view": "landing_gate", "issue": item}
        for vp in ("desktop", "mobile")
        for item in landing[vp].get("color_only_status", [])
    ] + [
        {"viewport": vp, "view": view, "issue": item}
        for vp in ("desktop", "mobile")
        for view, v in sweep[vp]["views"].items()
        if isinstance(v, dict)
        for item in v.get("colorOnlyStatus", [])
    ]

    criteria = {
        "tasks_a_to_e_passed": all(tasks[k].get("passed") for k in ("a", "b", "c", "d", "e")),
        "all_views_visited": len(sweep_view_errors) == 0,
        "zero_console_errors": len(total_console_errors) == 0,
        "zero_mobile_overflow_390px": max_overflow_mobile == 0,
        "zero_desktop_overflow_1280px": max_overflow_desktop == 0,
        "nav_max_6_items": nav_count is not None and nav_count <= 6,
        "body_font_ge_16px": bool(all_body_font_values) and all((fs or 0) >= 16 for fs in all_body_font_values),
        "font_large_390px_ok": bool(font_large_mobile.get("passed")),
        "secondary_text_ge_14px": len(small_text_views) == 0,
        "mobile_touch_targets_ge_44px": len(mobile_touch_violations) == 0,
        "wcag_aa_contrast_ge_4_5": len(all_contrast_issues) == 0,
        "status_not_color_only": len(all_color_only_status) == 0,
    }

    return {
        "criteria": criteria,
        "all_criteria_passed": all(criteria.values()),
        "sweep_view_errors": sweep_view_errors,
        "total_console_error_count": len(total_console_errors),
        "total_console_errors": total_console_errors,
        "max_overflow_mobile_390px": max_overflow_mobile,
        "max_overflow_desktop_1280px": max_overflow_desktop,
        "body_fonts": body_fonts,
        "nav_group_count": nav_group_count,
        "nav_top_level_count": nav_count,
        "min_contrast_observed": min_contrast,
        "contrast_issues_count": len(all_contrast_issues),
        "contrast_issues_preview": all_contrast_issues[:15],
        "small_text_view_count": len(small_text_views),
        "small_text_view_keys": list(small_text_views.keys()),
        "mobile_touch_violation_view_count": len(mobile_touch_violations),
        "color_only_status_issues": all_color_only_status,
        "font_large_mobile_summary": {
            "passed": font_large_mobile.get("passed"),
            "large_body_font_size": font_large_mobile.get("large_state", {}).get("bodyFontSize"),
            "large_overflow_px": font_large_mobile.get("large_state", {}).get("overflowPx"),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Playwright UI/UX & Ergonomics QA Check for RatUndTat Kommunal")
    parser.add_argument("--url", default="http://127.0.0.1:8090", help="Base URL of running RatUndTat app")
    parser.add_argument("--channel", default="auto", choices=["auto", "chromium", "msedge", "chrome"], help="Browser channel")
    parser.add_argument("--json-out", default="", help="Optional path to write full JSON report")
    parser.add_argument("--baseline", action="store_true", help="Baseline measurement mode: exit 0 even if ergonomic checks fail (fails only on runner crash)")
    args = parser.parse_args()

    sanitize_proxy_for_local(args.url)

    with sync_playwright() as p:
        browser = launch_browser(p, args.channel)
        try:
            report: dict[str, Any] = {
                "url": args.url,
                "landing_gate": check_landing_gate(browser, args.url),
                "font_large_mobile": check_font_large_mobile(browser, args.url),
                "tasks": {
                    "a": run_task_a(browser, args.url),
                    "b": run_task_b(browser, args.url),
                    "c": run_task_c(browser, args.url),
                    "d": run_task_d(browser, args.url),
                    "e": run_task_e(browser, args.url),
                },
                "sweep": sweep_all_views(browser, args.url),
            }
        finally:
            browser.close()

    summary = summarize_and_evaluate(report)
    report["summary"] = summary

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== RatUndTat QA UI Check ===")
    print(f"URL: {args.url}")
    for k in ("a", "b", "c", "d", "e"):
        t = report["tasks"][k]
        print(f"Task {k}: passed={t.get('passed')} | clicks_overview={t.get('clicks_from_overview')} | console_errs={len(t.get('console_errors', []))}")
    print(f"Views visited OK: {summary['criteria']['all_views_visited']} (errors={len(summary['sweep_view_errors'])})")
    print(f"Console errors total: {summary['total_console_error_count']}")
    print(f"Max overflow: mobile(390px)={summary['max_overflow_mobile_390px']}px | desktop(1280px)={summary['max_overflow_desktop_1280px']}px")
    print(f"Nav top-level items: {summary['nav_top_level_count']} (groups={summary['nav_group_count']} + #btnAccountPill, target <= 6)")
    print(f"Body font: {summary['body_fonts']} | Font-large(390px): {summary['font_large_mobile_summary']}")
    print(f"Views with <14px text (desktop/mobile/landing): {summary['small_text_view_count']} {summary['small_text_view_keys']}")
    print(f"Mobile views with <44px touch targets: {summary['mobile_touch_violation_view_count']}")
    print(f"Min contrast observed: {summary['min_contrast_observed']}:1 | Contrast issues: {summary['contrast_issues_count']}")
    print(f"Status color-only issues: {len(summary['color_only_status_issues'])}")
    print("Criteria:", json.dumps(summary["criteria"], ensure_ascii=False))

    if args.baseline:
        return 0
    return 0 if summary["all_criteria_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
