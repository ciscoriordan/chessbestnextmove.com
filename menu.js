/*
  Chess Best Move website: the header menu on narrow screens.

  The four links in the header are ordinary markup and need nothing from this file. All this
  file does is collapse them behind the Menu button on screens narrower than 560 pixels. The
  first thing it does is put the class "js-menu" on the <html> element, and the stylesheet
  swaps the row of links for the button only when that class is there. A browser with
  JavaScript turned off, or one that never receives this file, therefore shows the four links
  exactly as the site has always shown them, and the button stays out of the page. If anything
  in the setup below fails, the class is taken off again and the links come back.

  The pages load this file from <head> without defer, so the class is set before the first
  paint and the header is not drawn one way and then redrawn another.
*/
(function () {
  "use strict";

  var MARK = "js-menu";
  var NARROW = "(max-width: 559px)";
  var root = document.documentElement;

  root.classList.add(MARK);

  function build() {
    var header = document.querySelector(".site-header");
    var toggle = header && header.querySelector(".nav-toggle");
    var menu = document.getElementById("site-menu");
    var nav = menu && menu.closest(".site-nav");

    if (!header || !toggle || !menu || !nav) {
      throw new Error("The header menu markup is missing.");
    }

    var narrow = window.matchMedia(NARROW);
    var languages = header.querySelector('.language-picker');
    if (languages) {
      document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && languages.open) {
          languages.open = false;
          languages.querySelector('summary').focus();
        }
      });
      document.addEventListener('pointerdown', function (event) {
        if (!languages.contains(event.target)) languages.open = false;
      }, true);
      document.addEventListener('focusin', function (event) {
        if (!languages.contains(event.target)) languages.open = false;
      });
    }

    function isOpen() {
      return toggle.getAttribute("aria-expanded") === "true";
    }

    function open() {
      toggle.setAttribute("aria-expanded", "true");
      nav.classList.add("is-open");
      var first = menu.querySelector("a");
      if (first) {
        first.focus();
      }
    }

    function close(moveFocusToButton) {
      if (!isOpen()) {
        return;
      }
      toggle.setAttribute("aria-expanded", "false");
      nav.classList.remove("is-open");
      if (moveFocusToButton) {
        toggle.focus();
      }
    }

    toggle.addEventListener("click", function () {
      if (isOpen()) {
        close(false);
      } else {
        open();
      }
    });

    // Escape closes the menu from anywhere and hands the focus back to the button.
    document.addEventListener("keydown", function (event) {
      if (isOpen() && (event.key === "Escape" || event.key === "Esc")) {
        close(true);
      }
    });

    // A tap or a click outside the header closes it. The listener runs in the capture phase,
    // so it also closes when the tap lands on something that handles the event itself.
    document.addEventListener("pointerdown", function (event) {
      if (isOpen() && !header.contains(event.target)) {
        close(false);
      }
    }, true);

    // Moving the focus out of the header, by tabbing past the last link, closes it as well.
    document.addEventListener("focusin", function (event) {
      if (isOpen() && !header.contains(event.target)) {
        close(false);
      }
    });

    // A window wide enough for the row of links puts them back, so the open state goes with it.
    function onWidthChange() {
      if (!narrow.matches) {
        close(false);
      }
    }

    if (narrow.addEventListener) {
      narrow.addEventListener("change", onWidthChange);
    } else if (narrow.addListener) {
      narrow.addListener(onWidthChange); // Safari before version 14
    }
  }

  function start() {
    try {
      build();
    } catch (error) {
      root.classList.remove(MARK); // The four links are shown again.
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
