// SPDX-License-Identifier: GPL-3.0-or-later
import assert from 'node:assert/strict';
import test from 'node:test';

import {
    DEFAULT_RECENTS,
    EMOJI_CATEGORIES,
    EMOJI_GRID_COLS,
    getCategoryEmojis,
    moveGridSelection,
    searchEmojis,
    updateRecents,
} from '../../extension/emoji_data.js';

test('catalog exposes Android-style categories with Recents first and populated items', () => {
    assert.ok(EMOJI_CATEGORIES.length >= 7);
    assert.equal(EMOJI_CATEGORIES[0].id, 'recents');
    for (let i = 1; i < EMOJI_CATEGORIES.length; i++)
        assert.ok(EMOJI_CATEGORIES[i].items.length >= 24);
    assert.deepEqual(getCategoryEmojis(0, DEFAULT_RECENTS), DEFAULT_RECENTS);
});

test('searchEmojis matches French, English, and accent-insensitive queries', () => {
    assert.ok(searchEmojis('coeur').includes('❤️'));
    assert.ok(searchEmojis('heart').includes('❤️'));
    assert.ok(searchEmojis('café').includes('☕'));
    assert.ok(searchEmojis('cafe').includes('☕'));
    assert.ok(searchEmojis('feu').includes('🔥'));
    assert.ok(searchEmojis('linux').includes('🐧'));
    assert.deepEqual(searchEmojis('   '), []);
});

test('moveGridSelection navigates 2D grid rows and wraps left/right cleanly', () => {
    assert.equal(moveGridSelection(0, 20, 'right', EMOJI_GRID_COLS), 1);
    assert.equal(moveGridSelection(0, 20, 'left', EMOJI_GRID_COLS), 19);
    assert.equal(moveGridSelection(2, 20, 'down', EMOJI_GRID_COLS), 2 + EMOJI_GRID_COLS);
    assert.equal(moveGridSelection(2 + EMOJI_GRID_COLS, 20, 'up', EMOJI_GRID_COLS), 2);
    // Clamps cleanly at top and bottom rows.
    assert.equal(moveGridSelection(3, 20, 'up', EMOJI_GRID_COLS), 3);
    assert.equal(moveGridSelection(18, 20, 'down', EMOJI_GRID_COLS), 18);
});

test('updateRecents moves picked emoji to front without duplicates and respects limit', () => {
    const next = updateRecents(['😀', '🔥', '❤️'], '🔥', 3);
    assert.deepEqual(next, ['🔥', '😀', '❤️']);

    const capped = updateRecents(['😀', '🔥', '❤️'], '🚀', 3);
    assert.deepEqual(capped, ['🚀', '😀', '🔥']);
});
