(() => {
  const preview = document.querySelector(".screenshot-preview");
  if (typeof preview?.showModal !== "function") return;

  const picture = preview.querySelector("img");
  let opener;

  for (const link of document.querySelectorAll("a.shot, a.watch-shot")) {
    link.setAttribute("aria-haspopup", "dialog");
    link.addEventListener("click", (event) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const thumbnail = link.querySelector("img");
      picture.alt = thumbnail.alt;
      picture.src = link.href;
      preview.showModal();
      opener = link;
      event.preventDefault();
    });
  }

  // The image and close button fill the dialog. A click on the backdrop targets the dialog.
  preview.addEventListener("click", (event) => {
    if (event.target === preview) preview.close();
  });
  preview.addEventListener("close", () => {
    picture.removeAttribute("src");
    opener?.focus({ preventScroll: true });
  });
})();
