// 小型建元素工具。文字一律走 textContent，歌名和歌单名不会被当成 HTML。
export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "onclick" || key === "onchange" || key === "oninput") node[key] = value;
    else if (key === "disabled" || key === "checked" || key === "selected") node[key] = value;
    else if (value !== null && value !== undefined) node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

// 重画时保留焦点与光标，编辑中的输入不会被状态刷新打断。
export function replace(container, ...children) {
  const active = container.contains(document.activeElement) ? document.activeElement : null;
  const key = active?.dataset.key;
  const caret = active?.selectionStart;
  container.replaceChildren(...children.flat().filter(Boolean));
  if (!key) return;
  const again = container.querySelector(`[data-key="${CSS.escape(key)}"]`);
  again?.focus();
  if (caret !== undefined && caret !== null) again?.setSelectionRange?.(caret, caret);
}
