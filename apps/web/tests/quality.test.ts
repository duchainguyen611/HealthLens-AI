import { describe, expect, it } from "vitest";
import { FrameSelector, judge, laplacianVariance, meanAbsDiff, meanBrightness, toGray } from "@/lib/quality";

function rgba(w: number, h: number, f: (x: number, y: number) => number): Uint8ClampedArray {
  const out = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const v = f(x, y);
      const p = (y * w + x) * 4;
      out[p] = out[p + 1] = out[p + 2] = v;
      out[p + 3] = 255;
    }
  return out;
}

describe("quality metrics", () => {
  it("measures brightness", () => {
    const g = toGray(rgba(10, 10, () => 100), 10, 10);
    expect(meanBrightness(g)).toBeCloseTo(100, 0);
  });

  it("checkerboard is sharper than flat image", () => {
    const sharp = toGray(rgba(40, 40, (x, y) => ((x + y) % 2 ? 230 : 20)), 40, 40);
    const flat = toGray(rgba(40, 40, () => 128), 40, 40);
    expect(laplacianVariance(sharp, 40, 40)).toBeGreaterThan(1000);
    expect(laplacianVariance(flat, 40, 40)).toBe(0);
  });

  it("motion between identical frames is zero", () => {
    const a = toGray(rgba(5, 5, () => 50), 5, 5);
    expect(meanAbsDiff(a, a)).toBe(0);
    expect(meanAbsDiff(a, null)).toBe(0);
  });

  it("judge reports dark and blurry frames with text labels", () => {
    const v = judge({ brightness: 20, sharpness: 5, motion: 0 });
    expect(v.ok).toBe(false);
    expect(v.light.label).toBe("Quá tối");
    expect(v.focus.label).toBe("Mờ");
    expect(v.hint).toBeTruthy();
    expect(judge({ brightness: 130, sharpness: 200, motion: 1 }).ok).toBe(true);
  });
});

describe("FrameSelector", () => {
  it("fires after hold time and keeps the sharpest frame", () => {
    const s = new FrameSelector<string>(1000);
    expect(s.push(0, true, 10, () => "a")).toBe(false);
    expect(s.push(500, true, 50, () => "b")).toBe(false);
    expect(s.push(1000, true, 20, () => "c")).toBe(true);
    expect(s.take()).toBe("b");
  });

  it("resets the streak on a bad frame", () => {
    const s = new FrameSelector<string>(1000);
    s.push(0, true, 10, () => "a");
    s.push(600, false, 0, () => "x");
    expect(s.push(1200, true, 10, () => "b")).toBe(false);
  });
});
