import { initHero } from './modules/hero.js';
import { initScenes } from './modules/scenes.js';
import { initCredits } from './modules/credits.js';
import { initWays } from './modules/ways.js';
import { initDawn } from './modules/dawn.js';
import { initAvatar } from './modules/avatar.js';
import { initEmailLinks, initSocials } from './modules/socials.js';
import { initSpotify } from './modules/spotify.js';
import { initGithubActivity } from './modules/github-activity.js';
import { stageGrind } from './modules/grind-reveal.js';
import { initPlaylists } from './modules/playlists.js';
import { initLocalTime } from './modules/local-time.js';
import { prefersReducedMotion } from './modules/viewport.js';

document.addEventListener('DOMContentLoaded', () => {
    const hero = initHero();
    initScenes();
    initCredits();
    initWays();
    initAvatar();
    initSocials();
    initEmailLinks();
    initSpotify({ onCover: hero.hangCover });
    initGithubActivity().then(() => {
        if (!prefersReducedMotion()) stageGrind(document.querySelector('.grind'));
    });
    initPlaylists();
    initLocalTime().catch((error) => console.error('No clock:', error));
    initDawn(hero.opened).catch((error) => console.error('No morning today:', error));
});
