import {strict as assert} from "node:assert";
import {reviewLink} from "../../assets/field-kit-intake.mjs";

for (const trade of ["field","shop","appointment","other"]) {
  for (const gap of ["job","after","handoff","unknown"]) {
    assert.equal(reviewLink(trade, gap, false), "");
    const dest = new URL(reviewLink(trade, gap, true));
    assert.equal(dest.protocol, "mailto:");
    assert.equal(dest.pathname, "aaronreddix1987@gmail.com");
    assert.equal(dest.searchParams.get("subject"), "TTI Field Kit: business inquiry");
    assert.deepEqual([...dest.searchParams.keys()].sort(), ["body", "subject"]);
    assert.match(dest.searchParams.get("body"), /free missed-call review from your AI Front Office team/);
    assert.match(dest.searchParams.get("body"), /Please reply to this request by email only/);
  }
}
for (const args of [["","job",true],["field","",true],["toString","job",true],["field","__proto__",true],["shop","after","true"]]) {
  assert.equal(reviewLink(...args), "");
}
console.log("16 opt-in choices, all no-consent states and invalid input verified; no email sent.");
