console.log("① reglages-perso.js : fichier lu ✅");

const ROUGE = "#FF0000";
const EPAISSEUR_DESSIN = 3;   // de 1 à 20
const TAILLE_TEXTE = 14;      // de 5 à 100

let optionsFaites = false;
function reglerOptions() {
  if (optionsFaites || !window.PDFViewerApplicationOptions) return;
  optionsFaites = true;
  PDFViewerApplicationOptions.set("disablePreferences", true);
  PDFViewerApplicationOptions.set("localeProperties", { lang: "fr" });
  PDFViewerApplicationOptions.set(
    "highlightEditorColors",
    "red=#FF0000,yellow=#FFFF98,green=#53FFBC,blue=#80EBFF,pink=#FFCBE6"
  );
  console.log("② options du surlignage réglées ✅");
}

document.addEventListener("webviewerloaded", reglerOptions);

// Secours : on attend que PDF.js soit prêt, avec ou sans l'événement
const attente = setInterval(() => {
  const app = window.PDFViewerApplication;
  if (!app?.initializedPromise) return;
  clearInterval(attente);
  reglerOptions();

  app.initializedPromise.then(() => {
    document.documentElement.lang = "fr";
    const bus = app.eventBus;
    const T = globalThis.pdfjsLib?.AnnotationEditorParamsType ?? {
      FREETEXT_SIZE: 11, FREETEXT_COLOR: 12, INK_COLOR: 21, INK_THICKNESS: 22,
    };
    let dejaFait = false;

    bus.on("annotationeditormodechanged", ({ mode }) => {
      if (dejaFait || !mode || mode <= 0) return;
      dejaFait = true;
      const reglages = [
        [T.FREETEXT_COLOR, ROUGE, "editorFreeTextColor"],
        [T.FREETEXT_SIZE, TAILLE_TEXTE, "editorFreeTextFontSize"],
        [T.INK_COLOR, ROUGE, "editorInkColor"],
        [T.INK_THICKNESS, EPAISSEUR_DESSIN, "editorInkThickness"],
      ];
      for (const [type, value, idInput] of reglages) {
        bus.dispatch("switchannotationeditorparams", { source: window, type, value });
        const input = document.getElementById(idInput);
        if (input) input.value = value;
      }
      console.log("③ rouge, épaisseur et taille appliqués ✅");
    });
  });
}, 20);