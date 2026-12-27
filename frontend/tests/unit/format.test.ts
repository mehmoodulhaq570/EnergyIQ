import { describe, expect, it } from "vitest";

import { num, percent, pkr, pkrShort, years } from "@/lib/format";

describe("format", () => {
  it("groups rupees the Pakistani way", () => {
    expect(pkr(123456.7)).toBe("Rs. 1,23,457");
    expect(pkr(0)).toBe("Rs. 0");
    expect(pkr(null)).toBe("—");
    expect(pkr(Number.NaN)).toBe("—");
  });

  it("shortens to lakh and crore", () => {
    expect(pkrShort(950000)).toBe("Rs. 9.5 lakh");
    expect(pkrShort(1000000)).toBe("Rs. 10 lakh");
    expect(pkrShort(13500000)).toBe("Rs. 1.35 crore");
    expect(pkrShort(-5500000)).toBe("-Rs. 55 lakh");
    expect(pkrShort(45000)).toBe("Rs. 45,000");
    expect(pkrShort(undefined)).toBe("—");
  });

  it("formats numbers, percents and years", () => {
    expect(num(1234567)).toBe("12,34,567");
    expect(num(3.456, 1)).toBe("3.5");
    expect(num(null)).toBe("—");
    expect(percent(0.456)).toBe("46%");
    expect(percent(null)).toBe("—");
    expect(years(2.456)).toBe("2.5");
    expect(years(null)).toBe("—");
  });
});
