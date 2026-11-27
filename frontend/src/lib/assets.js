/** Chemin d'une ressource de frontend/public (préfixé par /static/ en production). */
export const asset = (path) => import.meta.env.BASE_URL + path.replace(/^\//, '')

/** Les icônes de types de fichiers sont stockées côté serveur sous la forme « img/matlab.png ». */
export const iconUrl = (icone) => (icone ? asset(icone) : null)
