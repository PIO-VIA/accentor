// SPDX-License-Identifier: GPL-3.0-or-later
// Pure Node.js unit tests for extension/positioning.js (edge flipping, multi-monitor, HiDPI, fallback).

import assert from 'node:assert/strict';
import test from 'node:test';

import {
    computePopupPosition,
    findMonitorIndex,
    isCursorRectValid,
} from '../../extension/positioning.js';

const SINGLE_MONITOR = [{x: 0, y: 0, width: 1920, height: 1080}];
const DUAL_MONITORS = [
    {x: 0, y: 0, width: 1920, height: 1080},
    {x: 1920, y: 0, width: 2560, height: 1440},
];
const POPUP = {width: 180, height: 56};

test('places popup centered above cursor by default', () => {
    const pos = computePopupPosition({
        cursor: {x: 500, y: 400, width: 2, height: 20},
        popupSize: POPUP,
        monitors: SINGLE_MONITOR,
        scaleFactor: 1,
    });

    assert.equal(pos.placement, 'above');
    assert.equal(pos.monitorIndex, 0);
    // Centered: 500 + 1 - 90 = 411; above: 400 - 56 - 6 = 338
    assert.equal(pos.x, 411);
    assert.equal(pos.y, 338);
});

test('flips popup below cursor near top screen edge', () => {
    const pos = computePopupPosition({
        cursor: {x: 500, y: 20, width: 2, height: 20},
        popupSize: POPUP,
        monitors: SINGLE_MONITOR,
        scaleFactor: 1,
    });

    assert.equal(pos.placement, 'below');
    // Below: 20 + 20 + 6 = 46
    assert.equal(pos.y, 46);
    assert.equal(pos.x, 411);
});

test('clamps horizontally near left and right screen edges', () => {
    const left = computePopupPosition({
        cursor: {x: 10, y: 400, width: 2, height: 20},
        popupSize: POPUP,
        monitors: SINGLE_MONITOR,
        scaleFactor: 1,
    });
    assert.equal(left.x, 8); // default margin = 8

    const right = computePopupPosition({
        cursor: {x: 1910, y: 400, width: 2, height: 20},
        popupSize: POPUP,
        monitors: SINGLE_MONITOR,
        scaleFactor: 1,
    });
    assert.equal(right.x, 1920 - 180 - 8);
});

test('supports multi-monitor placement and keeps popup inside secondary monitor', () => {
    const pos = computePopupPosition({
        cursor: {x: 1930, y: 300, width: 2, height: 20},
        popupSize: POPUP,
        monitors: DUAL_MONITORS,
        scaleFactor: 1,
    });

    assert.equal(pos.monitorIndex, 1);
    assert.equal(pos.placement, 'above');
    assert.equal(pos.x, 1920 + 8); // clamped to secondary monitor left edge + margin
});

test('scales gap and margin with HiDPI scaleFactor', () => {
    const pos = computePopupPosition({
        cursor: {x: 10, y: 400, width: 2, height: 20},
        popupSize: POPUP,
        monitors: SINGLE_MONITOR,
        scaleFactor: 2,
    });

    // margin = 8 * 2 = 16, gap = 6 * 2 = 12
    assert.equal(pos.x, 16);
    assert.equal(pos.y, 400 - 56 - 12);
});

test('uses fallbackRect when cursor is missing, sentinel, zero, or out of bounds', () => {
    const fallbackRect = {x: 200, y: 100, width: 1000, height: 800};

    for (const invalidCursor of [
        null,
        {x: -1, y: -1, width: 0, height: 0},
        {x: 0, y: 0, width: 0, height: 0},
        {x: 99999, y: 99999, width: 2, height: 20},
        {x: Number.NaN, y: 100, width: 2, height: 20},
    ]) {
        assert.equal(isCursorRectValid(invalidCursor, SINGLE_MONITOR), false);
        const pos = computePopupPosition({
            cursor: invalidCursor,
            popupSize: POPUP,
            monitors: SINGLE_MONITOR,
            fallbackRect,
        });
        assert.equal(pos.placement, 'fallback');
        assert.equal(pos.x, 200 + (1000 - 180) / 2);
        assert.equal(pos.y, 100 + 800 * 0.25);
    }
});

test('handles empty monitor list and constrained viewports gracefully', () => {
    const empty = computePopupPosition({
        cursor: {x: 100, y: 100, width: 2, height: 20},
        popupSize: POPUP,
        monitors: [],
    });
    assert.deepEqual(empty, {x: 0, y: 0, placement: 'fallback', monitorIndex: -1});
    assert.equal(findMonitorIndex({x: 10, y: 10, width: 1, height: 1}, []), -1);

    const tiny = computePopupPosition({
        cursor: {x: 100, y: 30, width: 2, height: 20},
        popupSize: POPUP,
        monitors: [{x: 0, y: 0, width: 220, height: 80}],
    });
    assert.ok(tiny.x >= 8);
    assert.ok(tiny.y >= 8);
});
