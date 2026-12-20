// 在仓库根目录执行，仅测试同目录的设计样例，不连接 M1 服务。
const root = require("node:path");
const pw = require(
    root.resolve("doc/mvp/m1/prototype/node_modules/playwright"),
  ),
  assert = require("node:assert/strict"),
  fs = require("fs");
const url = require("url").pathToFileURL(
  "doc/mvp/m1/design/assets/kc-task-v0.2/preview.html",
).href;
(async () => {
  const browser = await pw.chromium.launch({
    channel: "msedge",
    headless: true,
  });
  const out = "output/playwright/kc-task-design";
  fs.mkdirSync(out, { recursive: true });
  try {
    const p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const errs = [];
    p.on("pageerror", (e) => {
      console.log("error", e);
      errs.push(e.message);
    });
    p.setDefaultTimeout(3000);
    const q = (s) => p.locator(s),
      click = (id) =>
        q('[data-action="' + id + '"]')
          .first()
          .click(),
      txt = async (s = "main") => q(s).innerText(),
      has = async (text, s = "main") =>
        assert((await txt(s)).includes(text), text + " not found in " + s),
      input = (n, s) => q("[name=" + n + "]").fill(s),
      ok = () => q("#confirm").click(),
      cancel = () => q("#cancel").click();
    const sizes = [
      [1440, 900],
      [1024, 768],
      [390, 844],
      [320, 660],
    ];
    let runs = 0;
    const check = async (name, snap = false) => {
      const bad = await p.evaluate(() =>
        [
          ...document.querySelectorAll(
            "body,nav,main,article,.box,section,button,.item,.bar,.row,dialog[open],.inset,header,summary",
          ),
        ]
          .filter((e) => e.offsetWidth && e.scrollWidth > e.clientWidth + 2)
          .map((e) => e.outerHTML.slice(0, 90)),
      );
      assert.deepEqual(bad, [], name + " overflow " + JSON.stringify(bad));
      runs++;
      if (snap) await p.screenshot({ path: out + "/" + name + ".png" });
    };
    await p.goto(url);
    console.log("browser", browser.version(), await p.title());
    const data = await p.evaluate(() => ({
      names: kc.map((k) => k[0]),
      tasks: baseline.map((t) => [t.name, t.core, t.related, t.pre]),
    }));
    const design = fs.readFileSync(
      root.join(__dirname, "../../model/KC_Task_Relationships.md"),
      "utf8",
    );
    data.names.forEach((name, i) =>
      assert(design.includes("| K" + (i + 1) + " " + name + " |")),
    );
    data.tasks.forEach(([name, core, related, pre], i) => {
      const task = "T" + (i + 1);
      assert(
        design.includes(
          "| " +
            task +
            " " +
            name +
            " · " +
            (core ? "K" + core : "综合") +
            " |",
        ),
      );
      const row = design
        .split("### 5.3")[1]
        .split("## 6.")[0]
        .split("\n")
        .find(
          (line) =>
            line.startsWith("| T") &&
            line.split("|")[1].trim().split("、").includes(task),
        );
      assert(row, "missing relation for " + task);
      assert.equal(
        row.split("|")[2].trim(),
        related.map((n) => "K" + n).join("、") || "无",
      );
      assert.equal(
        row.split("|")[3].trim(),
        pre.map((n) => "T" + n).join("、") || "无",
      );
    });
    await check("initial", true);
    await has("直接考查 · 2");
    await q("#q").fill("未找到的知识");
    await has("未找到匹配项");
    await click("clear");
    for (const [w, h] of sizes) {
      await p.setViewportSize({ width: w, height: h });
      await p.reload();
      await check(w + "-workspace", w === 390);
      await click("add");
      await check(w + "-add", w === 390);
      await cancel();
      await click("t:4");
      await check(w + "-task", w === 1440);
      await click("edit");
      await q("#relations summary").click();
      await check(w + "-edit");
      await p.keyboard.press("Escape");
      await click("nav:1");
      await check(w + "-claims", w === 1440);
      await click("claim:6");
      await has("不重复评价");
      await has("从分数除数");
      await click("nav:2");
      await check(w + "-target", w === 1440);
      await click("read:3");
      await check(w + "-goal-dialog");
      await q("#close").click();
      await click("nav:3");
      await check(w + "-space", w === 1440);
      await has("90%");
      await has("待加强");
      await click("nav:4");
      await check(w + "-student", w === 390 || w === 1440);
      await click("score:4");
      await q("dialog summary").click();
      await has("8 杯", "dialog");
      await p.waitForFunction(
        () =>
          document.querySelector("dialog details").getBoundingClientRect()
            .bottom <=
          document.querySelector("dialog footer").getBoundingClientRect().top +
            1,
      );
      await check(w + "-evidence", w === 390);
      await cancel();
      await click("width");
      await check(w + "-narrow", w === 1024);
      const states = [
        "平均值达到",
        "部分未测",
        "未测",
        "评价处理中",
        "定义缺失",
        "本目标不评价",
        "待复测",
        "评价失败",
      ];
      for (let i = 0; i < states.length; i++) {
        await q("#scene").selectOption(String(i));
        await has(states[i]);
        await check(w + "-scene" + i);
        if (i !== 5) {
          await click("score:4");
          if (i === 4) assert(!(await txt("dialog")).includes("完成要求"));
          await check(w + "-dialog" + i);
          await cancel();
        }
        if (i === 6) await has("91.8%");
      }
    }
    await p.setViewportSize({ width: 1366, height: 768 });
    await p.reload();
    for (let n = 1; n <= 8; n++) {
      await click("k:" + n);
      await q(".box summary").first().click();
      await check("k" + n);
    }
    await click("tab:1");
    for (let n = 1; n <= 10; n++) {
      await q('#items [data-action="t:' + n + '"]').click();
      await q(".box summary").first().click();
      await check("t" + n);
    }
    await click("goK:7");
    await click("back");
    await click("goT:8");
    await has("根据部分量");
    await click("back");
    await click("delete");
    await cancel();
    await click("t:1");
    await click("delete");
    await has("仅剩", "dialog");
    await cancel();
    await click("t:3");
    await click("delete");
    await has("前置引用", "dialog");
    await cancel();
    await click("t:4");
    await click("edit");
    await q("#relations summary").click();
    await q('[name=related][value="3"]').check();
    await ok();
    await has("重复项", "#error");
    await cancel();
    await click("t:3");
    await click("edit");
    await q("#relations summary").click();
    await q('[name=pre][value="4"]').check();
    await ok();
    await has("循环", "#error");
    await cancel();
    await click("t:4");
    await click("edit");
    await input("u", "解释数量关系");
    await q("[name=explains]").check();
    await ok();
    await has("重复", "#error");
    await cancel();
    await click("edit");
    await q("[name=core]").selectOption("7");
    await ok();
    await has("教学依据", "#error");
    await input("reason", "测试核心变更");
    await ok();
    await has("第 6、8 页");
    await click("goK:7");
    await has("直接考查 · 2");
    await q("#reset").click();
    await ok();
    await click("add");
    await input(
      "name",
      "模拟验证姓名很长的知识任务，检查在工作台中的换行及保留手工调整的关系",
    );
    await input("description", "仅用于测试");
    await input("req", "判断情境\n算出组数");
    await ok();
    await has("已保存在本页");
    await click("goK:3");
    await has("直接考查 · 3");
    await check("three");
    await click("lock");
    await has("直接考查 · 2");
    assert.equal(await q("[data-action=add]").count(), 0);
    await click("t:4");
    assert.equal(await q("[data-action=delete]").count(), 0);
    await click("lock");
    await has("直接考查 · 3");
    await click("t:11");
    await click("delete");
    await ok();
    await has("直接考查 · 2");
    await click("check");
    await has("覆盖完整", "dialog");
    await cancel();
    await click("nav:1");
    for (let n = 1; n <= 10; n++) {
      await click("claim:" + n);
      await check("claim" + n);
    }
    await click("nav:2");
    await click("toggle");
    await has("10");
    for (let n = 1; n <= 10; n++) {
      await click("read:" + n);
      await check("read" + n);
      await cancel();
    }
    await click("toggle");
    assert(await q("[data-action=preview]").isDisabled());
    await q('[name=goal][value="3"]').check();
    await click("preview");
    await has("96%");
    await has("1 / 1");
    await click("nav:2");
    await q('[name=goal][value="3"]').uncheck();
    await q('[name=goal][value="10"]').check();
    await click("preview");
    await has("本目标不评价");
    assert.equal(await q('[data-action="score:8"]').count(), 0);
    await p.reload();
    await click("nav:2");
    await click("toggle");
    await click("preview");
    for (let i = 1; i <= 10; i++) {
      await click("score:" + i);
      await check("score" + i);
      await cancel();
    }
    await p.reload();
    await click("tab:1");
    await q('#items [data-action="t:4"]').click();
    await click("delete");
    await ok();
    await has("直接考查 · 1");
    await click("lock");
    await has("直接考查 · 2");
    await p.reload();
    await click("tab:1");
    await q('#items [data-action="t:4"]').click();
    await click("edit");
    await q("#relations summary").click();
    await q('[name=pre][value="1"]').check();
    await ok();
    await has("教学依据", "#error");
    await input("reason", "用等分作对照");
    await ok();
    await has("用等分作对照");
    await click("goT:1");
    await q(".box summary").click();
    await has("求能分成多少份", ".box");
    await click("back");
    await has("用等分作对照");
    await click("lock");
    await click("k:4");
    await has("教学中运用 · 4");
    await click("t:4");
    assert(!(await txt(".box")).includes("用等分作对照"));
    await click("nav:3");
    await click("score:3");
    await p.keyboard.press("Escape");
    assert.equal(await q("dialog").isVisible(), false);
    await click("nav:4");
    await click("width");
    await click("width");
    assert.deepEqual(errs, []);
    console.log("PASS", runs, "layout checks. Page errors", errs);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
