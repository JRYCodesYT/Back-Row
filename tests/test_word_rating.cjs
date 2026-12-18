const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../backrow/assets/report.js"), "utf8");
const start = source.indexOf("  function rating(");
const end = source.indexOf("  function scoreColor(", start);
assert.ok(start >= 0 && end > start);
const impl = vm.runInNewContext(
  "(function () { const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));"
  + source.slice(start, end) + "return wordRating; })()"
);
const normal = [2.8, 4.1, 1.55, 2.3];
const check = (size, contrast, detail, level, min, max) => {
  const result = impl(size, contrast, detail, normal, false);
  assert.equal(result.level, level);
  assert.ok(result.score >= min && result.score <= max, JSON.stringify(result));
};
check(8, 8, 1.45, "amber", 4, 7); // blurry but ample size and source contrast
check(2.7, 8, 2.7, "amber", 4, 7); // small without detail collapse
check(8, 1.45, 2.1, "amber", 4, 7); // one severe signal is not enough
check(2.5, 8, 1.4, "red", 0, 3); // small and low rendered detail agree
check(8, 8, 1.13, "red", 0, 3); // very little visible ink remains
check(8, 8, 6, "green", 8, 10);
assert.equal(impl(8, 0, null, normal, false).level, "unknown");
console.log("7 word-rating cases passed");
