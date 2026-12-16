import { StrictMode } from "react";
import { createRoot, hydrateRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./styles.css";

// A public page arrives already drawn (scripts/prerender.mjs writes one HTML file per page, its
// address in data-ssr): React takes it over in place. Any other address gets an empty root
// (the inline script under it clears a page drawn for another address) and is drawn fresh.
const root = document.getElementById("root")!;
const app = (
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>
);
if (root.dataset.ssr === window.location.pathname && root.firstChild) hydrateRoot(root, app);
else createRoot(root).render(app);
