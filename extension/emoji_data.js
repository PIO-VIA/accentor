// SPDX-License-Identifier: GPL-3.0-or-later
// Pure emoji catalog, bilingual (FR/EN) search, and 2D grid navigation helpers.
// Kept free of GJS/GI imports so it can be unit-tested directly with Node.js.

export const EMOJI_GRID_COLS = 8;
export const MAX_RECENT_EMOJIS = 24;

export const DEFAULT_RECENTS = [
    '😂', '❤️', '🔥', '👍', '😊', '✨', '🎉', '🙏',
    '😍', '🤔', '😎', '👏', '💯', '🚀', '☕', '😭',
];

/**
 * Curated Android-style emoji categories with bilingual (French + English) search keywords.
 * Each entry is [emoji, keywords].
 */
export const EMOJI_CATEGORIES = [
    {
        id: 'recents',
        icon: '🕒',
        label: 'Récents',
        items: [],
    },
    {
        id: 'smileys',
        icon: '😀',
        label: 'Smileys',
        items: [
            ['😀', 'sourire heureux content smile grin happy'],
            ['😃', 'sourire joie heureux smile happy'],
            ['😄', 'sourire rire heureux laugh smile'],
            ['😁', 'sourire dents grin beam'],
            ['😆', 'rire mdr lol laugh xd'],
            ['😅', 'sueur rire ouf sweat relief'],
            ['😂', 'rire larmes mdr lol joy tears'],
            ['🤣', 'rofl mdr rire mort de rire'],
            ['😊', 'sourire timide content blush warm'],
            ['😇', 'ange innocent angel halo'],
            ['🙂', 'sourire leger slight smile'],
            ['🙃', 'inverse sarcasme upside down'],
            ['😉', 'clin oeil wink'],
            ['😌', 'soulage calme relieved peaceful'],
            ['😍', 'amour yeux coeurs love heart eyes'],
            ['🥰', 'amour coeurs adore love'],
            ['😘', 'bisou baiser kiss love'],
            ['😋', 'miam delicieux yum tasty'],
            ['😛', 'langue blague tongue playful'],
            ['😜', 'clin oeil langue fou wink tongue'],
            ['🤪', 'fou dingue crazy goofy'],
            ['🤨', 'sceptique sourcil raised eyebrow'],
            ['🧐', 'monocle reflexion curieux inspect'],
            ['🤓', 'intello lunettes nerd geek'],
            ['😎', 'cool lunettes soleil sunglasses'],
            ['🤩', 'etoiles fan star struck'],
            ['🥳', 'fete anniversaire party celebrate'],
            ['😏', 'malin sourire smirk'],
            ['😒', 'blase agace unamused'],
            ['😞', 'decu triste disappointed sad'],
            ['😔', 'pensif triste pensive'],
            ['😕', 'confus perplexe confused'],
            ['🥺', 'suppliant mignon yeux pleading'],
            ['😢', 'pleure larme triste cry sad'],
            ['😭', 'pleure sanglot triste sob cry'],
            ['😤', 'enerve vapeur hmph frustrated'],
            ['😠', 'colere fache angry mad'],
            ['😡', 'furieux rage angry'],
            ['🤯', 'choc esprit explose mind blown'],
            ['😳', 'gene rougir flushed shocked'],
            ['🥵', 'chaud sueur hot'],
            ['🥶', 'froid glace cold freezing'],
            ['😱', 'peur cri horreur scream fear'],
            ['🤗', 'calin hug'],
            ['🤔', 'reflechir penser hmm think'],
            ['🤭', 'oups main bouche oops giggle'],
            ['🤫', 'chut silence shush quiet'],
            ['😶', 'muet sans voix speechless'],
            ['😐', 'neutre poker face neutral'],
            ['🙄', 'yeux ciel agace eye roll'],
            ['😬', 'grimace gene awkward'],
            ['😴', 'dormir sommeil zzz sleep'],
            ['🤤', 'baver envie drool'],
            ['😷', 'masque malade mask sick'],
            ['🤒', 'fievre malade sick'],
            ['🤢', 'nausee malade sick'],
            ['🤠', 'cowboy chapeau western'],
            ['🤡', 'clown drole'],
            ['👻', 'fantome halloween ghost'],
            ['💀', 'crane mort skull dead'],
            ['👽', 'extraterrestre alien'],
            ['🤖', 'robot ia bot ai'],
        ],
    },
    {
        id: 'gestures',
        icon: '👋',
        label: 'Gestes',
        items: [
            ['👋', 'salut coucou bonjour wave hello hi'],
            ['🤚', 'main levee stop hand'],
            ['✋', 'main stop high five'],
            ['👌', 'ok parfait nice'],
            ['🤌', 'italien geste pinched fingers'],
            ['🤏', 'petit peu pinch small'],
            ['✌️', 'paix victoire peace victory'],
            ['🤞', 'doigts croises chance luck'],
            ['🤟', 'amour rock love you'],
            ['🤘', 'rock metal horns'],
            ['🤙', 'appel cool shaka call'],
            ['👈', 'gauche doigt left point'],
            ['👉', 'droite doigt right point'],
            ['👆', 'haut doigt up point'],
            ['👇', 'bas doigt down point'],
            ['☝️', 'un doigt idee index'],
            ['👍', 'pouce haut ok bien like thumbs up'],
            ['👎', 'pouce bas non dislike thumbs down'],
            ['✊', 'poing force fist'],
            ['👊', 'coup poing check fist bump'],
            ['👏', 'applaudir bravo clap'],
            ['🙌', 'hourra mains levee celebrate hooray'],
            ['🫶', 'coeur mains love heart hands'],
            ['🤝', 'poignee main accord deal handshake'],
            ['🙏', 'merci priere svp please thanks pray'],
            ['💪', 'muscle force fort strong flex'],
            ['✍️', 'ecrire stylo write'],
            ['🧠', 'cerveau idee smart brain'],
            ['👀', 'yeux regarder look eyes'],
            ['👂', 'oreille ecouter ear listen'],
            ['🙋', 'lever main question raise hand'],
            ['🤦', 'facepalm desespere'],
            ['🤷', 'hausser epaules sais pas shrug'],
            ['🧑‍💻', 'developpeur code ordinateur dev programmer'],
            ['🎉', 'fete confettis party'],
            ['💃', 'danse fete dance'],
        ],
    },
    {
        id: 'hearts',
        icon: '❤️',
        label: 'Symboles',
        items: [
            ['❤️', 'coeur rouge amour heart red love'],
            ['🧡', 'coeur orange heart'],
            ['💛', 'coeur jaune heart yellow'],
            ['💚', 'coeur vert heart green'],
            ['💙', 'coeur bleu heart blue'],
            ['💜', 'coeur violet heart purple'],
            ['🖤', 'coeur noir heart black'],
            ['🤍', 'coeur blanc heart white'],
            ['💔', 'coeur brise triste broken heart'],
            ['❣️', 'coeur exclamation heart'],
            ['💕', 'deux coeurs amour hearts'],
            ['💖', 'coeur brillant sparkling heart'],
            ['💘', 'coeur fleche cupidon heart arrow'],
            ['🔥', 'feu flamme chaud top fire lit hot'],
            ['✨', 'etincelles magie brillant sparkles magic'],
            ['⭐', 'etoile favori star'],
            ['🌟', 'etoile brillante glowing star'],
            ['💫', 'etoile filante dizzy'],
            ['💥', 'explosion boom bang'],
            ['💯', 'cent parfait 100 score'],
            ['✅', 'valide coche ok check done'],
            ['❌', 'croix erreur non cross cancel'],
            ['⚠️', 'attention alerte warning'],
            ['❓', 'question interrogation'],
            ['❗', 'exclamation important'],
            ['⚡', 'eclair rapide energie lightning fast'],
            ['🎵', 'musique note music'],
            ['🎶', 'musique notes song'],
            ['💬', 'bulle message chat speech'],
            ['💭', 'pensee bulle thought'],
            ['💤', 'dormir zzz sleep'],
            ['🔔', 'cloche notification bell'],
            ['📌', 'epingle pin'],
            ['🏷️', 'etiquette tag label'],
            ['🔗', 'lien chaine link'],
            ['♻️', 'recycler vert recycle'],
        ],
    },
    {
        id: 'nature',
        icon: '🐶',
        label: 'Nature',
        items: [
            ['🐶', 'chien chiot dog puppy'],
            ['🐱', 'chat minou cat kitty'],
            ['🐭', 'souris mouse'],
            ['🐰', 'lapin rabbit bunny'],
            ['🦊', 'renard fox'],
            ['🐻', 'ours bear'],
            ['🐼', 'panda'],
            ['🐨', 'koala'],
            ['🐯', 'tigre tiger'],
            ['🦁', 'lion'],
            ['🐸', 'grenouille frog'],
            ['🐵', 'singe monkey'],
            ['🐧', 'pingouin manchot linux tux penguin'],
            ['🐦', 'oiseau bird'],
            ['🦆', 'canard duck'],
            ['🦉', 'hibou chouette owl'],
            ['🐝', 'abeille miel bee'],
            ['🦋', 'papillon butterfly'],
            ['🐢', 'tortue lent turtle'],
            ['🐙', 'poulpe pieuvre octopus'],
            ['🐬', 'dauphin dolphin'],
            ['🐳', 'baleine whale'],
            ['🌸', 'fleur cerisier sakura flower'],
            ['🌹', 'rose fleur amour'],
            ['🌻', 'tournesol soleil sunflower'],
            ['🌷', 'tulipe fleur tulip'],
            ['🌱', 'plante pousse sprout'],
            ['🌲', 'sapin arbre foret tree'],
            ['🍀', 'trefle chance clover luck'],
            ['🍁', 'feuille erable automne maple'],
            ['🌍', 'terre monde planete earth world'],
            ['🌙', 'lune nuit moon night'],
            ['☀️', 'soleil beau temps sun sunny'],
            ['🌈', 'arc en ciel rainbow'],
            ['🌧️', 'pluie nuage rain'],
            ['❄️', 'neige hiver flocon snow'],
        ],
    },
    {
        id: 'food',
        icon: '🍕',
        label: 'Nourriture',
        items: [
            ['🍏', 'pomme verte apple green'],
            ['🍎', 'pomme rouge apple'],
            ['🍌', 'banane banana'],
            ['🍉', 'pasteque watermelon'],
            ['🍇', 'raisin grapes'],
            ['🍓', 'fraise strawberry'],
            ['🍒', 'cerises cherries'],
            ['🍑', 'peche peach'],
            ['🍍', 'ananas pineapple'],
            ['🥑', 'avocat avocado'],
            ['🌶️', 'piment epice chili hot'],
            ['🥐', 'croissant matin france boulangerie'],
            ['🥖', 'baguette pain france bread'],
            ['🧀', 'fromage cheese'],
            ['🍔', 'burger hamburger'],
            ['🍟', 'frites fries'],
            ['🍕', 'pizza'],
            ['🌭', 'hot dog'],
            ['🌮', 'taco mexicain'],
            ['🥗', 'salade sante salad'],
            ['🍜', 'ramen nouilles soupe noodles'],
            ['🍝', 'pates spaghetti pasta'],
            ['🍣', 'sushi japon'],
            ['🍦', 'glace cornet ice cream'],
            ['🍩', 'donut beignet'],
            ['🍪', 'cookie biscuit'],
            ['🎂', 'gateau anniversaire cake birthday'],
            ['🍰', 'part gateau dessert cake'],
            ['🍫', 'chocolat chocolate'],
            ['🍿', 'popcorn cinema'],
            ['☕', 'cafe tasse chaud coffee espresso'],
            ['🍵', 'the vert matcha tea'],
            ['🥤', 'boisson soda gobelet drink'],
            ['🍺', 'biere beer'],
            ['🍷', 'vin rouge wine'],
            ['🥂', 'champagne trinquer sante cheers'],
        ],
    },
    {
        id: 'activities',
        icon: '⚽',
        label: 'Activités',
        items: [
            ['⚽', 'football foot ballon soccer'],
            ['🏀', 'basket basketball'],
            ['🏈', 'football americain'],
            ['🎾', 'tennis'],
            ['🏐', 'volley volleyball'],
            ['🎱', 'billard pool'],
            ['🏓', 'ping pong tennis table'],
            ['🥊', 'boxe gant boxing'],
            ['⛳', 'golf'],
            ['🚴', 'velo cyclisme bike'],
            ['🏊', 'natation nager swim'],
            ['🏆', 'trophe coupe victoire trophy win'],
            ['🥇', 'medaille or premier gold medal'],
            ['🥈', 'medaille argent silver'],
            ['🥉', 'medaille bronze'],
            ['🎯', 'cible objectif dart target'],
            ['🎮', 'jeu video manette gaming'],
            ['🕹️', 'arcade joystick'],
            ['🎲', 'de jeu hasard dice'],
            ['🧩', 'puzzle piece'],
            ['♟️', 'echecs chess'],
            ['🎭', 'theatre masque drama'],
            ['🎨', 'peinture art palette'],
            ['🎬', 'cinema film clap movie'],
            ['🎤', 'micro chant karaoke mic'],
            ['🎧', 'casque audio musique headphones'],
            ['🎸', 'guitare musique guitar'],
            ['🎹', 'piano clavier musique'],
            ['🥁', 'batterie tambour drums'],
            ['🎪', 'cirque circus'],
            ['🎟️', 'billet ticket'],
            ['🎁', 'cadeau anniversaire gift present'],
        ],
    },
    {
        id: 'objects',
        icon: '💡',
        label: 'Objets',
        items: [
            ['🚗', 'voiture auto car'],
            ['🚲', 'velo bicyclette bike'],
            ['🚀', 'fusee espace lancement rocket launch'],
            ['✈️', 'avion voyage vol plane travel'],
            ['⛵', 'voilier bateau boat'],
            ['🏠', 'maison accueil home house'],
            ['🏢', 'bureau immeuble office'],
            ['🗼', 'tour eiffel paris tower'],
            ['🏖️', 'plage vacances beach'],
            ['🏔️', 'montagne neige mountain'],
            ['📱', 'telephone mobile smartphone phone'],
            ['💻', 'ordinateur portable pc laptop code'],
            ['⌨️', 'clavier touches keyboard'],
            ['🖥️', 'ecran ordinateur desktop'],
            ['💡', 'ampoule idee lumiere idea bulb'],
            ['🔋', 'batterie energie battery'],
            ['📷', 'appareil photo camera'],
            ['🎥', 'camera video film'],
            ['⏰', 'reveil heure alarme alarm clock'],
            ['📅', 'calendrier date agenda calendar'],
            ['📎', 'trombone piece jointe paperclip'],
            ['✏️', 'crayon ecrire pencil'],
            ['📝', 'note memo ecrire'],
            ['📁', 'dossier fichier folder'],
            ['📊', 'graphique stats chart'],
            ['🔒', 'cadenas securite prive lock security'],
            ['🔑', 'cle acces mot de passe key'],
            ['🔨', 'marteau outil hammer'],
            ['🔧', 'cle outil reglage wrench'],
            ['⚙️', 'parametres engrenage settings gear'],
            ['🧪', 'test laboratoire science'],
            ['🎈', 'ballon fete balloon'],
            ['🎊', 'confettis fete'],
            ['📣', 'megaphone annonce'],
            ['🔍', 'loupe recherche search'],
            ['📦', 'colis paquet package'],
        ],
    },
];

/**
 * Strip combining diacritics and lowercase a string for fast FR/EN search.
 *
 * @param {string} value
 * @returns {string}
 */
export function normalizeQuery(value) {
    return String(value ?? '')
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLowerCase()
        .trim();
}

/**
 * Return the list of emojis for a category index (handling dynamic Recents at index 0).
 *
 * @param {number} categoryIndex
 * @param {string[]} recents
 * @returns {string[]}
 */
export function getCategoryEmojis(categoryIndex, recents = DEFAULT_RECENTS) {
    const safeIdx = Math.max(0, Math.min(categoryIndex, EMOJI_CATEGORIES.length - 1));
    const category = EMOJI_CATEGORIES[safeIdx];
    if (category.id === 'recents')
        return recents.length > 0 ? [...recents] : [...DEFAULT_RECENTS];
    return category.items.map(([emoji]) => emoji);
}

/**
 * Filter all emojis across categories using bilingual keywords (FR + EN).
 *
 * @param {string} rawQuery
 * @returns {string[]}
 */
export function searchEmojis(rawQuery) {
    const query = normalizeQuery(rawQuery);
    if (!query)
        return [];

    const terms = query.split(/\s+/).filter(Boolean);
    const seen = new Set();
    const results = [];

    for (const category of EMOJI_CATEGORIES) {
        if (category.id === 'recents')
            continue;
        for (const [emoji, keywords] of category.items) {
            if (seen.has(emoji))
                continue;
            const hay = `${emoji} ${keywords}`;
            if (terms.every(term => hay.includes(term))) {
                seen.add(emoji);
                results.push(emoji);
            }
        }
    }

    return results;
}

/**
 * Compute next highlighted index inside a 2D emoji grid.
 *
 * @param {number} current
 * @param {number} count
 * @param {string} direction - 'left' | 'right' | 'up' | 'down'
 * @param {number} [cols]
 * @returns {number}
 */
export function moveGridSelection(current, count, direction, cols = EMOJI_GRID_COLS) {
    if (count <= 0)
        return 0;
    const clamped = Math.max(0, Math.min(current, count - 1));
    switch (direction) {
    case 'left':
        return (clamped - 1 + count) % count;
    case 'right':
        return (clamped + 1) % count;
    case 'up':
        return clamped - cols >= 0 ? clamped - cols : clamped;
    case 'down':
        return clamped + cols < count ? clamped + cols : clamped;
    default:
        return clamped;
    }
}

/**
 * Record an emoji pick at the front of the recents list without duplicates.
 *
 * @param {string[]} recents
 * @param {string} emoji
 * @param {number} [limit]
 * @returns {string[]}
 */
export function updateRecents(recents, emoji, limit = MAX_RECENT_EMOJIS) {
    if (!emoji)
        return [...recents];
    const filtered = recents.filter(item => item !== emoji);
    filtered.unshift(emoji);
    return filtered.slice(0, limit);
}
