import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";
import "./lib/i18n";

// jsdom has no modal dialogs.
HTMLDialogElement.prototype.showModal = function () {
  this.setAttribute("open", "");
};
HTMLDialogElement.prototype.close = function () {
  this.removeAttribute("open");
};
window.scrollTo = () => undefined;
afterEach(cleanup);
