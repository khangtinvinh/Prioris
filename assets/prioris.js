// Điều hướng qua page_link thật của Streamlit để giữ dữ liệu trong phiên.
export default function navigation({data}) {
  const main = document.querySelector('[data-testid="stMain"]');
  const header = document.querySelector(".st-key-topbar");
  const menu = header?.querySelector("#toggle-menu");
  if (!header || !menu || !main) return;
  const events = new AbortController();
  const listen = (node, name, fn) => node.addEventListener(name, fn, {signal:events.signal});
  const narrow = matchMedia("(max-width:1020px)");
  const motion = matchMedia("(prefers-reduced-motion:reduce)");
  const scroll = () => motion.matches ? "instant" : "smooth";
  const groups = header.querySelectorAll(".submenu");

  function openSubmenu(current) {
    for (const group of groups) {
      group.classList.toggle("expanded",group === current);
      group.querySelector(".chevron").setAttribute("aria-expanded",String(group === current));
    }
  }
  function openMenu(enabled) {
    header.classList.toggle("open",enabled);
    menu.setAttribute("aria-expanded",String(enabled));
    openSubmenu(null);
  }
  openMenu(false);
  listen(menu,"click",() => openMenu(!header.classList.contains("open")));
  listen(narrow,"change",() => openMenu(false));
  listen(document,"keydown",event => {
    if (event.key === "Escape") openMenu(false);
  });
  for (const group of groups) {
    const item = group.closest('[class*="st-key-item_"]');
    listen(item,"pointerenter",event => {
      if (!narrow.matches && event.pointerType === "mouse") openSubmenu(group);
    });
    listen(item,"pointerleave",() => {
      if (!narrow.matches) openSubmenu(null);
    });
    listen(group.querySelector(".chevron"),"click",() => {
      openSubmenu(group.classList.contains("expanded") ? null : group);
    });
    listen(item,"focusout",event => {
      if (!item.contains(event.relatedTarget)) openSubmenu(null);
    });
  }

  // Lệnh mở hộp thoại được thực hiện đúng một lần sau khi trang đích đã sẵn sàng.
  const targets = {
    stats: ".section-heading", top: ".st-key-glass_next", method: ".method",
    add: ".st-key-add_profile button", import: ".st-key-import_csv button"
  };
  let timer;
  function run(task, attempts=0) {
    clearTimeout(timer);
    if (!task) {
      main.scrollTo({top:0,behavior:scroll()});
      return;
    }
    const target = main.querySelector(".st-key-view_" + data + " " + targets[task]);
    if (!target || target.disabled) {
      if (attempts < 70) timer = setTimeout(() => run(task,attempts+1),80);
      return;
    }
    if (target.matches("button")) target.click();
    else target.scrollIntoView({block:"start",behavior:scroll()});
  }
  listen(document,"click",event => {
    if (!header.contains(event.target) || event.target.closest("a")) openMenu(false);
    const button = event.target.closest("button[data-go]");
    if (!button) return;
    openMenu(false);
    const page = Number(button.dataset.go);
    const task = button.dataset.task || "";
    if (page === data) return run(task);
    const link = header.querySelector(".st-key-item_" + page + " a");
    if (link) {
      main.dataset.priorisAction = page + ":" + task;
      link.click();
    }
  });
  if (main.dataset.priorisAction) {
    const [page,task] = main.dataset.priorisAction.split(":");
    delete main.dataset.priorisAction;
    if (Number(page) === data && task) timer = setTimeout(() => run(task),140);
  }
  const dispose = animateContent(main, data);
  return () => {
    clearTimeout(timer);
    events.abort();
    dispose();
  };
}

// Phần nội dung chạy độc lập với trình chiếu và hiệu ứng tuyết.
function animateContent(main, page) {
  const view = main.querySelector(".st-key-view_" + page);
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  if (!view || motion.matches) return () => {};

  const pending = new WeakSet();
  const counters = new Map();
  const ease = "cubic-bezier(.18,.78,.21,1)";
  const panels = '[class*="st-key-glass_"],[data-testid="stForm"],[data-testid="stDataFrame"]';
  const values = '[data-testid="stMetricValue"],.st-key-view_2 [data-testid="stCaptionContainer"]';
  const targets = [panels, ".shortcuts", ".section-heading", ".method", ".totals", ".ring", ".short-list", ".barlayer .trace.bars", values].join(",");
  let scanFrame = 0;


  function reveal(node, delay = 0, offset = 14) {
    node.animate([{opacity:0, translate:"0 " + offset + "px"}, {opacity:1, translate:"0 0"}],
                 {duration:420, delay, easing:ease, fill:"backwards"});
  }

  // Chỉ lớp số hiển thị đếm dần. Giá trị gốc vẫn dành cho trình đọc màn hình.
  function countUp(node) {
    const total = Number(node.textContent.replaceAll(",", ""));
    if (!Number.isFinite(total) || total <= 0) return;
    const start = performance.now();
    function tick(now) {
      const fraction = Math.min(1, Math.max(0, (now - start) / 760));
      if (fraction === 1 || !node.isConnected || motion.matches) {
        delete node.dataset.counter;
        counters.delete(node);
        return;
      }
      const value = Math.round(total * (1 - (1 - fraction) ** 3));
      node.dataset.counter = value.toLocaleString("en-US");
      counters.set(node, requestAnimationFrame(tick));
    }
    tick(start);
  }

  function enter(node) {
    if (node.dataset.arrived || motion.matches) return;
    node.dataset.arrived = "yes";
    if (node.matches(".shortcuts")) {
      reveal(node.firstElementChild,0,26);
      node.querySelectorAll(".quick-grid button").forEach((button,i) => reveal(button,i*65,24));
    } else if (node.matches(".method")) {
      reveal(node.firstElementChild,0,22);
      reveal(node.lastElementChild,110,32);
    } else if (node.matches(".totals")) {
      node.querySelectorAll("strong").forEach(countUp);
      node.querySelectorAll(":scope > div").forEach((item,i) => reveal(item, i*45, 8));
    } else if (node.matches(".ring")) {
      node.parentElement.querySelectorAll(".legend > div").forEach((row,i) => reveal(row,100+i*75,8));
    } else if (node.matches(".short-list")) {
      node.querySelectorAll("tbody tr").forEach((row,i) => reveal(row,i*55,8));
    } else if (node.matches(".trace.bars")) {
      node.querySelectorAll(".point").forEach((bar,i) => {
        bar.style.transformBox = "fill-box";
        bar.style.transformOrigin = "center bottom";
        bar.animate([{transform:"scaleY(0)"},{transform:"scaleY(1)"}],
                    {duration:570, delay:i*50, easing:ease, fill:"backwards"});
      });
    } else if (node.matches(values)) {
      reveal(node, 0, 6);
    } else {
      reveal(node, node.matches(".st-key-glass_status,.st-key-glass_Sorting") ? 80 : 0);
    }
  }

  // Mỗi khối chỉ xuất hiện một lần khi cuộn đến, kể cả khi cuộn ngược.
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      enter(entry.target);
    }
  }, {root:main, threshold:0.04});

  function scan() {
    scanFrame = 0;
    for (const node of view.querySelectorAll(targets)) {
      if (node.matches(values)) {
        const current = node.textContent.trim();
        if (!current || node.dataset.lastValue === current) continue;
        if (node.dataset.arrived && !motion.matches) {
          reveal(node,0,5);
          const card = node.closest('[data-testid="stMetric"]') || node;
          card.animate([{backgroundColor:"#dfeeff"},{backgroundColor:"transparent"}],
                       {duration:680, easing:"ease-out"});
        }
        node.dataset.lastValue = current;
      }
      if (node.dataset.arrived || pending.has(node)) continue;
      if (node.matches(".trace.bars") && !node.querySelector(".point path")) continue;
      pending.add(node);
      observer.observe(node);
    }

  }

  // Plotly và Streamlit có thể hoàn tất dựng bảng sau lần hiển thị đầu tiên.
  const changes = new MutationObserver(records => {
    if (scanFrame || records.every(record => record.target.closest?.(".hoverlayer"))) return;
    scanFrame = requestAnimationFrame(scan);
  });
  scan();
  changes.observe(view, {subtree:true, childList:true, characterData:true});
  return () => {
    changes.disconnect();
    observer.disconnect();
    cancelAnimationFrame(scanFrame);
    for (const [node, frame] of counters) {
      cancelAnimationFrame(frame);
      delete node.dataset.counter;
    }
  };
}
