// First-party, local-only composer. No caller/customer data, cookies, storage or network calls.
const trades = Object.freeze({
  field: "a field or home service business",
  shop: "a repair or auto shop",
  appointment: "an appointment-based business",
  other: "a local business",
});
const gaps = Object.freeze({
  job: "We miss calls during jobs or appointments.",
  after: "We miss calls after hours.",
  handoff: "We lose calls between people or shifts.",
  unknown: "We do not yet track when calls go unanswered.",
});
const inbox = "aaronreddix1987@gmail.com";
const subject = "TTI Field Kit: business inquiry";

export function reviewLink(trade, gap, permission) {
  if (permission !== true || !Object.hasOwn(trades, trade) || !Object.hasOwn(gaps, gap)) return "";
  const body = `Hi TTI,\n\nI would like a free missed-call review from your AI Front Office team. I run ${trades[trade]}. ${gaps[gap]} What would you change first?\n\nPlease reply to this request by email only. I have not requested calls, texts or marketing emails.`;
  return `mailto:${inbox}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

if (typeof document !== "undefined") {
  const box = document.getElementById("kit-intake");
  if (box) {
    const $ = id => document.getElementById(id);
    const trade = $("kit-trade"), gap = $("kit-gap"), permission = $("kit-permit");
    const compose = $("kit-compose"), status = $("kit-status");
    const sync = () => {
      const url = reviewLink(trade.value, gap.value, permission.checked);
      if (url) compose.setAttribute("href", url); else compose.removeAttribute("href");
      compose.setAttribute("aria-disabled", String(!url));
      status.textContent = url ? "Your draft is ready. Review it in your mail app and press Send." :
        "Choose both answers and allow an email reply to continue.";
    };
    [trade, gap, permission].forEach(input => input.addEventListener("change", sync));
    compose.addEventListener("click", e => {
      if (!compose.hasAttribute("href")) {
        e.preventDefault();
        (!trade.value ? trade : !gap.value ? gap : permission).focus();
        return;
      }
      status.textContent = "If a draft opened, press Send there. No draft? Use the review form below.";
    });
    sync();
    box.hidden = false;
  }
}
