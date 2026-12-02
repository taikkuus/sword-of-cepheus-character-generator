"use strict";

const mechanicalDetail = document.getElementById("mechanical-detail");
const detailResize = new ResizeObserver(positionMechanicalDetail);
let detailTrigger = null;

function closeMechanicalDetail(restoreFocus = false) {
  const trigger = detailTrigger;
  if (!trigger) return;
  detailTrigger = null;
  detailResize.disconnect();
  mechanicalDetail.hidePopover();
  mechanicalDetail.replaceChildren();
  trigger.setAttribute("aria-expanded", "false");
  if (restoreFocus && trigger.isConnected) trigger.focus({preventScroll: true});
}

function positionMechanicalDetail() {
  if (!detailTrigger) return;
  if (!detailTrigger.isConnected) return closeMechanicalDetail();
  const anchor = detailTrigger.getBoundingClientRect();
  const viewport = window.visualViewport;
  const gutter = 10;
  const viewportWidth = viewport?.width ?? window.innerWidth;
  const viewportHeight = viewport?.height ?? window.innerHeight;
  const leftEdge = (viewport?.offsetLeft ?? 0) + gutter;
  const topEdge = (viewport?.offsetTop ?? 0) + gutter;
  const rightEdge = leftEdge + viewportWidth - gutter * 2;
  const bottomEdge = topEdge + viewportHeight - gutter * 2;
  const width = Math.min(480, rightEdge - leftEdge);
  mechanicalDetail.style.width = `${width}px`;
  mechanicalDetail.style.maxHeight = `${Math.min(viewportHeight * .65, bottomEdge - topEdge)}px`;
  const height = mechanicalDetail.getBoundingClientRect().height;
  const right = anchor.right + gutter;
  const toRight = right + width <= rightEdge;
  const toLeft = anchor.left - width - gutter >= leftEdge;
  const x = toRight ? right : toLeft ? anchor.left - width - gutter
    : Math.min(anchor.left, rightEdge - width);
  const below = anchor.bottom + gutter;
  const y = toRight || toLeft ? anchor.top
    : below + height <= bottomEdge ? below : anchor.top - height - gutter;
  mechanicalDetail.style.left = `${Math.max(leftEdge, x)}px`;
  mechanicalDetail.style.top = `${Math.max(topEdge, Math.min(y, bottomEdge - height))}px`;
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
    detailResize.observe(mechanicalDetail, {box: "border-box"});
    detailResize.observe(content);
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
window.visualViewport?.addEventListener("resize", positionMechanicalDetail);
window.visualViewport?.addEventListener("scroll", positionMechanicalDetail);
window.addEventListener("scroll", event => {
  if (!(event.target instanceof Node) || !mechanicalDetail.contains(event.target)) positionMechanicalDetail();
}, true);
