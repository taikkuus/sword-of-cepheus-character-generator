"use strict";

const mechanicalDetail = document.getElementById("mechanical-detail");
let detailTrigger = null;

function closeMechanicalDetail(restoreFocus = false) {
  const trigger = detailTrigger;
  if (!trigger) return;
  detailTrigger = null;
  mechanicalDetail.hidePopover();
  mechanicalDetail.replaceChildren();
  trigger.setAttribute("aria-expanded", "false");
  if (restoreFocus && trigger.isConnected) trigger.focus({preventScroll: true});
}

function positionMechanicalDetail() {
  if (!detailTrigger) return;
  if (!detailTrigger.isConnected) return closeMechanicalDetail();
  const anchor = detailTrigger.getBoundingClientRect();
  const gutter = 10;
  const width = Math.min(480, window.innerWidth - gutter * 2);
  mechanicalDetail.style.width = `${width}px`;
  const height = mechanicalDetail.getBoundingClientRect().height;
  const right = anchor.right + gutter;
  const toRight = right + width <= window.innerWidth - gutter;
  const toLeft = anchor.left >= width + gutter * 2;
  const x = toRight ? right : toLeft ? anchor.left - width - gutter
    : Math.min(anchor.left, window.innerWidth - width - gutter);
  const below = anchor.bottom + gutter;
  const y = toRight || toLeft ? anchor.top
    : below + height <= window.innerHeight - gutter ? below : anchor.top - height - gutter;
  mechanicalDetail.style.left = `${Math.max(gutter, x)}px`;
  mechanicalDetail.style.top = `${Math.max(gutter, Math.min(y, window.innerHeight - height - gutter))}px`;
}

function detailPopover(title, draw, label = title) {
  const button = decisionButton(label, () => {
    if (detailTrigger === button) return closeMechanicalDetail(true);
    closeMechanicalDetail();
    detailTrigger = button;
    button.setAttribute("aria-expanded", "true");
    const heading = element("h3", title);
    heading.id = "mechanical-detail-title";
    const close = decisionButton("Close details", () => closeMechanicalDetail(true), "btn");
    const header = element("div", undefined, "detail-heading");
    header.append(heading, close);
    const content = element("div");
    draw(content);
    mechanicalDetail.replaceChildren(header, content);
    mechanicalDetail.showPopover();
    positionMechanicalDetail();
    close.focus({preventScroll: true});
  }, "reference-trigger");
  button.dataset.detailTrigger = "";
  button.setAttribute("aria-label", label === title ? title : `${label} for ${title}`);
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-controls", mechanicalDetail.id);
  button.setAttribute("aria-expanded", "false");
  return button;
}

document.addEventListener("pointerdown", event => {
  if (detailTrigger && !mechanicalDetail.contains(event.target) && !detailTrigger.contains(event.target)) {
    closeMechanicalDetail();
  }
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && detailTrigger) {
    event.preventDefault();
    closeMechanicalDetail(true);
  }
});
window.addEventListener("resize", positionMechanicalDetail);
window.addEventListener("scroll", event => {
  if (!(event.target instanceof Node) || !mechanicalDetail.contains(event.target)) positionMechanicalDetail();
}, true);
