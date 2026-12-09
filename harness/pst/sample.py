"""The pilot's plan: which encodings are made and who decodes which of them.

A cell is one (version, question). An encoding is one (cell, encoder). A game
is one (encoding, decoder). pilot_plan() lists every encoding and draws the
games so that players, pairs of players and cells are all used evenly; the
rules it keeps are spelt out in its docstring.

How the games are drawn:

1. Who decodes whom. The players are relabelled at random and the games are
   laid out in blocks; in a block with offset k, the player at position i
   decodes the player at position i + k (wrapping round). The offsets 1..P-1
   are dealt out in rounds, each round a fresh random order of all of them.
2. Which cell. Block by block, the games of a block are matched to the cells
   used least so far, among the cells that are new to both the decoder and
   the encoder.
3. Repair. A game with no such cell gets one by swapping two cells along a
   chain of earlier games; a last pass moves games from the busiest cells to
   the quietest in the same way. Both always succeed, so the restarts are a
   safety net, and a second chance at spreading cells evenly along the list.

The only source of randomness is the random() method of one random.Random
made from the seed (see _generator), and the work is done on list positions
rather than on the ids, so the same arguments give the same plan in every
process and on every machine. The seed may be any whole number: a negative
one is as good as any other, and -n is a different seed from n.
"""
import random
from collections import deque

# A plan is accepted at once if, after every whole block, the most-used and
# the least-used cell are at most this many games apart. Otherwise another
# attempt is made, and the best of MAX_ATTEMPTS is returned.
SPREAD_TARGET = 3
MAX_ATTEMPTS = 5

# How many of the least-used cells a repair considers on each side.
REPAIR_CHOICES = 8


class _Failed(Exception):
    """One attempt went wrong; pilot_plan starts another."""


def pilot_plan(seed: int, versions: list[str], question_ids: list[str],
               n_players: int, decodings_per_player: int) -> dict:
    """The encodings to collect and the games to play, drawn from the seed.

    Returns {"encodings": [...], "games": [...]}. "encodings" is every
    (version, question_id, encoder_index): versions in the given order, then
    questions in the given order, then encoders 0..P-1. "games" is P*D tuples
    (version, question_id, encoder_index, decoder_index). The indices are
    positions in the caller's list of players. The seed is any whole number,
    negative ones included; -n and n are different seeds.

    The games keep all of these rules (P players, D decodings per player):
      a. every player decodes exactly D games;
      b. every player's encodings are decoded exactly D times in total;
      c. nobody decodes their own encoding;
      d. the ordered pairs (decoder, encoder) are used equally often, to
         within one game;
      e. no encoding is decoded twice;
      f. no decoder gets the same cell twice;
      g. the cells are used equally often, to within one game;
      h. the list is D blocks of P games, and in every block each player
         decodes once and is the encoder once, so a run stopped after any
         whole number of blocks is still balanced over players. Rule d also
         holds for the first k blocks taken alone, for every k.
    Cells are spread along the list as well: at the pilot's sizes their
    counts stay within a game of each other after every block. When D is
    close to the number of cells the spread along the list is wider; rule g,
    for the whole list, still holds.

    Raises ValueError for arguments that cannot be planned, and RuntimeError
    if no valid plan is found within MAX_ATTEMPTS attempts.
    """
    versions, question_ids = list(versions), list(question_ids)
    _check_arguments(seed, versions, question_ids, n_players, decodings_per_player)
    cells = [(version, question_id) for version in versions for question_id in question_ids]
    encodings = [(version, question_id, encoder)
                 for version, question_id in cells for encoder in range(n_players)]

    rng = _generator(seed)
    best_spread, best_blocks = None, None
    for _ in range(MAX_ATTEMPTS):
        try:
            blocks = _draw_blocks(rng, n_players, len(cells), decodings_per_player)
        except _Failed:
            continue
        spread = _worst_spread(blocks, len(cells))
        if best_spread is None or spread < best_spread:
            best_spread, best_blocks = spread, blocks
        if spread <= SPREAD_TARGET:
            break
    if best_blocks is None:
        raise RuntimeError(
            f"no valid plan found in {MAX_ATTEMPTS} attempts for seed={seed}, {n_players} players, "
            f"{len(cells)} cells, {decodings_per_player} decodings per player"
        )
    games = [(*cells[cell], encoder, decoder)
             for block in best_blocks for decoder, encoder, cell in block]
    return {"encodings": encodings, "games": games}


def _check_arguments(seed, versions, question_ids, n_players, decodings_per_player):
    """Raise ValueError for arguments pilot_plan cannot work with."""
    if not isinstance(seed, int):
        raise ValueError(f"seed must be a whole number; got {seed!r}")
    for name, items in (("versions", versions), ("question_ids", question_ids)):
        if not items:
            raise ValueError(f"{name} is empty")
        repeated = [item for position, item in enumerate(items) if item in items[:position]]
        if repeated:
            raise ValueError(f"{name} contains duplicates: {repeated!r}")
    if n_players < 2:
        raise ValueError(
            f"n_players must be at least 2 (nobody decodes their own encoding); got {n_players}"
        )
    if decodings_per_player < 1:
        raise ValueError(f"decodings_per_player must be at least 1; got {decodings_per_player}")
    n_cells = len(versions) * len(question_ids)
    if decodings_per_player > n_cells:
        raise ValueError(
            f"decodings_per_player={decodings_per_player} is more than the {n_cells} cells "
            f"({len(versions)} versions x {len(question_ids)} questions): not supported, "
            "because a decoder never gets the same cell twice"
        )


# --- Randomness. Built on rng.random() alone: it is the one method whose
# --- output Python promises to keep the same from version to version.

def _generator(seed):
    """The random numbers for a seed. Negative seeds get numbers of their own.

    random.Random(-n) gives the same numbers as random.Random(n), which would
    make -n and n the same plan. So a negative seed is handed over as its
    text ("-7"), which Python turns into a number of its own with sha512, the
    same in every process. A seed of 0 or more is handed over as it is.
    """
    if seed < 0:
        return random.Random(str(seed))
    return random.Random(seed)


def _below(rng, n):
    """A random whole number from 0 to n - 1."""
    return min(int(rng.random() * n), n - 1)


def _shuffle(rng, items):
    """Put a list in random order, in place."""
    for i in range(len(items) - 1, 0, -1):
        j = _below(rng, i + 1)
        items[i], items[j] = items[j], items[i]


def _least_used(rng, colouring, cells, limit):
    """Up to `limit` of the given cells, fewest games first, ties in random order."""
    ranked = sorted((colouring.count[cell], rng.random(), cell) for cell in cells)
    return [cell for _, _, cell in ranked[:limit]]


# --- The games and their cells.

class _Colouring:
    """The games so far and the cell each one has, indexed both ways.

    decoder[g], encoder[g], block[g] and cell[g] describe game g (cell is -1
    until it has one). by_decoder[d][c] is the game in which player d decodes
    cell c, or -1; by_encoder[e][c] is the game in which e's encoding of cell
    c is decoded, or -1. count[c] is the number of games on cell c.
    """

    def __init__(self, n_players, n_cells):
        self.n_players = n_players
        self.n_cells = n_cells
        self.decoder, self.encoder, self.block, self.cell = [], [], [], []
        self.by_decoder = [[-1] * n_cells for _ in range(n_players)]
        self.by_encoder = [[-1] * n_cells for _ in range(n_players)]
        self.count = [0] * n_cells

    def add_game(self, decoder, encoder, block):
        """Add a game with no cell yet; returns its number."""
        self.decoder.append(decoder)
        self.encoder.append(encoder)
        self.block.append(block)
        self.cell.append(-1)
        return len(self.cell) - 1

    def put(self, game, cell):
        """Give a game its cell. The cell must be new to both of its players."""
        decoder, encoder = self.decoder[game], self.encoder[game]
        if (self.cell[game] >= 0 or self.by_decoder[decoder][cell] >= 0
                or self.by_encoder[encoder][cell] >= 0):
            raise _Failed("a cell was given twice")
        self.cell[game] = cell
        self.by_decoder[decoder][cell] = game
        self.by_encoder[encoder][cell] = game
        self.count[cell] += 1

    def take(self, game):
        """Take a game's cell away again."""
        cell = self.cell[game]
        self.by_decoder[self.decoder[game]][cell] = -1
        self.by_encoder[self.encoder[game]][cell] = -1
        self.count[cell] -= 1
        self.cell[game] = -1

    def chain(self, player, as_encoder, first, second):
        """The games reached from a player by following cells first, second, first, ...

        The walk starts at the player's game on cell `first` (the game where
        the player is the encoder, or the decoder), goes to that game's other
        player, on to that player's game on cell `second`, and so on until
        there is no next game. The player must have no game on `second`: the
        walk then never comes back, and swapping the two cells along it
        breaks no rule.
        """
        games = []
        cell = first
        while len(games) <= 2 * self.n_players:
            table = self.by_encoder if as_encoder else self.by_decoder
            game = table[player][cell]
            if game < 0:
                return games
            games.append(game)
            player = self.decoder[game] if as_encoder else self.encoder[game]
            as_encoder = not as_encoder
            cell = second if cell == first else first
        raise _Failed("a chain of games did not end")

    def swap(self, games, a, b):
        """Exchange cells a and b on the games of a chain."""
        new_cells = [b if self.cell[game] == a else a for game in games]
        for game in games:
            self.take(game)
        for game, cell in zip(games, new_cells):
            self.put(game, cell)

    def running(self, cell, last_block):
        """The number of games on a cell after each of the blocks 0..last_block."""
        per_block = [0] * (last_block + 1)
        for row in self.by_decoder:
            if row[cell] >= 0:
                per_block[self.block[row[cell]]] += 1
        counts, total = [], 0
        for n in per_block:
            total += n
            counts.append(total)
        return counts


def _draw_blocks(rng, n_players, n_cells, per_player):
    """One attempt at the whole plan: a list of blocks of (decoder, encoder, cell)."""
    relabel = list(range(n_players))
    _shuffle(rng, relabel)
    offsets = []
    while len(offsets) < per_player:
        one_round = list(range(1, n_players))
        _shuffle(rng, one_round)
        offsets.extend(one_round[:per_player - len(offsets)])

    colouring = _Colouring(n_players, n_cells)
    blocks = []
    for block, offset in enumerate(offsets):
        games = [colouring.add_game(relabel[i], relabel[(i + offset) % n_players], block)
                 for i in range(n_players)]
        _fill_block(rng, colouring, games, block)
        blocks.append(games)
    _even_out(rng, colouring, len(blocks))

    result = []
    for games in blocks:
        _shuffle(rng, games)
        result.append([(colouring.decoder[g], colouring.encoder[g], colouring.cell[g])
                       for g in games])
    broken = _broken_rule(result, n_players, n_cells, per_player)
    if broken:
        raise _Failed(broken)
    return result


def _fill_block(rng, colouring, games, block):
    """Give each game of a new block a cell, using the least-used cells possible.

    Cells are offered one at a time, least-used first (a cell already taken
    in this block counts as used once more). A cell is accepted if the block
    can use it once more, moving other games of the block to other cells
    where needed. A cell that is refused could never be accepted later in the
    block, so it is dropped. Games left without a cell have none that is new
    to both players, and are placed by _place_stuck.
    """
    n_cells = colouring.n_cells
    takers = []                      # takers[c]: positions in `games` that may take cell c
    for cell in range(n_cells):
        can = [i for i, g in enumerate(games)
               if colouring.by_decoder[colouring.decoder[g]][cell] < 0
               and colouring.by_encoder[colouring.encoder[g]][cell] < 0]
        _shuffle(rng, can)
        takers.append(can)

    given = [-1] * len(games)        # the cell each game has been given so far
    extra = [0] * n_cells            # times each cell has been taken in this block
    offered = list(range(n_cells))
    n_placed = 0
    while n_placed < len(games) and offered:
        level = min(colouring.count[c] + extra[c] for c in offered)
        lowest = [c for c in offered if colouring.count[c] + extra[c] == level]
        cell = lowest[_below(rng, len(lowest))]
        if _make_room(cell, takers, given):
            extra[cell] += 1
            n_placed += 1
        else:
            offered.remove(cell)

    stuck = []
    for i, game in enumerate(games):
        if given[i] >= 0:
            colouring.put(game, given[i])
        else:
            stuck.append(game)
    _shuffle(rng, stuck)
    for game in stuck:
        _place_stuck(rng, colouring, game, block)


def _make_room(cell, takers, given):
    """Use `cell` once more in the block, if some reshuffle of the block allows it.

    Looks for a game that may take the cell; if that game already has a cell,
    for another game that may take the cell it gives up, and so on until a
    game without a cell is reached. Changes `given` and returns True if such
    a line of games exists; otherwise changes nothing and returns False.
    """
    wants = {}                       # game position -> the cell it would move to
    vacated_by = {}                  # game position -> the position that gave that cell up
    queue = deque([(cell, -1)])
    while queue:
        target, giver = queue.popleft()
        for i in takers[target]:
            if i in wants or given[i] == target:
                continue
            wants[i] = target
            vacated_by[i] = giver
            if given[i] < 0:
                while i >= 0:
                    given[i] = wants[i]
                    i = vacated_by[i]
                return True
            queue.append((given[i], i))
    return False


def _place_stuck(rng, colouring, game, block):
    """Give a cell to a game that has none new to both its decoder and its encoder.

    Take a cell `a` new to the decoder and a cell `b` new to the encoder.
    Swapping a and b along the chain that starts at the encoder's game on a
    leaves a new to both players; swapping along the chain that starts at the
    decoder's game on b leaves b new to both (Konig's edge-colouring
    argument). Of the candidates, the swap that least disturbs the spread of
    cells along the blocks is made.
    """
    decoder, encoder = colouring.decoder[game], colouring.encoder[game]
    new_to_decoder = [c for c in range(colouring.n_cells) if colouring.by_decoder[decoder][c] < 0]
    new_to_encoder = [c for c in range(colouring.n_cells) if colouring.by_encoder[encoder][c] < 0]
    new_to_both = [c for c in new_to_decoder if colouring.by_encoder[encoder][c] < 0]
    if new_to_both:                  # an earlier repair in this block made room
        colouring.put(game, _least_used(rng, colouring, new_to_both, 1)[0])
        return

    new_to_decoder = _least_used(rng, colouring, new_to_decoder, REPAIR_CHOICES)
    new_to_encoder = _least_used(rng, colouring, new_to_encoder, REPAIR_CHOICES)
    running = {c: colouring.running(c, block) for c in new_to_decoder + new_to_encoder}
    best = None
    for a in new_to_decoder:
        for b in new_to_encoder:
            for chain, cell in ((colouring.chain(encoder, True, a, b), a),
                                (colouring.chain(decoder, False, b, a), b)):
                harm = _harm(colouring, chain, a, b, running, block, cell)
                choice = (harm, len(chain), rng.random(), chain, a, b, cell)
                if best is None or choice[:3] < best[:3]:
                    best = choice
    _, _, _, chain, a, b, cell = best
    colouring.swap(chain, a, b)
    colouring.put(game, cell)


def _even_out(rng, colouring, n_blocks):
    """Move games from the busiest cells to the quietest until all are within one.

    For a busiest cell a and a quietest cell b there is always a chain with
    one more game on a than on b; swapping the two cells along it moves one
    game's worth from a to b. Every swap brings the counts closer together,
    so there are never more swaps than games.
    """
    n_cells = colouring.n_cells
    last_block = n_blocks - 1
    for _ in range(len(colouring.cell) + 1):
        high, low = max(colouring.count), min(colouring.count)
        if high - low <= 1:
            return
        busiest = [c for c in range(n_cells) if colouring.count[c] == high]
        quietest = [c for c in range(n_cells) if colouring.count[c] == low]
        busiest = _least_used(rng, colouring, busiest, REPAIR_CHOICES)
        quietest = _least_used(rng, colouring, quietest, REPAIR_CHOICES)
        running = {c: colouring.running(c, last_block) for c in busiest + quietest}
        best = None
        for a in busiest:
            for b in quietest:
                # A chain with one more game on a than on b starts at a decoder
                # that has a but not b, and has an odd number of games.
                for decoder in range(colouring.n_players):
                    if colouring.by_decoder[decoder][a] < 0 or colouring.by_decoder[decoder][b] >= 0:
                        continue
                    chain = colouring.chain(decoder, False, a, b)
                    if len(chain) % 2 == 0:
                        continue
                    harm = _harm(colouring, chain, a, b, running, last_block)
                    choice = (harm, len(chain), rng.random(), chain, a, b)
                    if best is None or choice[:3] < best[:3]:
                        best = choice
        if best is None:
            raise _Failed("no chain to even out the cells")
        _, _, _, chain, a, b = best
        colouring.swap(chain, a, b)
    raise _Failed("the cells could not be evened out")


def _harm(colouring, chain, a, b, running, last_block, new_cell=None):
    """How much a swap of cells a and b along a chain unsettles the spread of cells.

    The spread is measured, over the blocks 0..last_block and the two cells,
    as the sum of squared distances between a cell's running count and its
    fair share, (block + 1) * P / C. The result is the change in that sum
    (negative: the swap helps), scaled by C * C to stay in whole numbers.
    `new_cell`, if given, is the cell a new game in the last block then takes.
    """
    n_cells, n_players = colouring.n_cells, colouring.n_players
    gain_a = [0] * (last_block + 1)  # change in the number of games on a, per block
    for game in chain:
        gain_a[colouring.block[game]] += -1 if colouring.cell[game] == a else 1
    change = 0
    moved = 0
    for block in range(last_block + 1):
        moved += gain_a[block]
        old_a, old_b = running[a][block], running[b][block]
        new_a, new_b = old_a + moved, old_b - moved
        if block == last_block and new_cell == a:
            new_a += 1
        if block == last_block and new_cell == b:
            new_b += 1
        share = (block + 1) * n_players
        change += ((n_cells * new_a - share) ** 2 - (n_cells * old_a - share) ** 2
                   + (n_cells * new_b - share) ** 2 - (n_cells * old_b - share) ** 2)
    return change


# --- Checks on a finished attempt.

def _broken_rule(blocks, n_players, n_cells, per_player):
    """The first of the rules a to h that the blocks break, or None."""
    games = [game for block in blocks for game in block]
    players = list(range(n_players))
    if len(blocks) != per_player:
        return "h: wrong number of blocks"
    for block in blocks:
        if (sorted(decoder for decoder, _, _ in block) != players
                or sorted(encoder for _, encoder, _ in block) != players):
            return "a, b, h: a block is not one decoding and one encoding per player"
    if any(decoder == encoder for decoder, encoder, _ in games):
        return "c: a player decodes their own encoding"
    pair_counts = [[0] * n_players for _ in players]
    for decoder, encoder, _ in games:
        pair_counts[decoder][encoder] += 1
    off_diagonal = [pair_counts[d][e] for d in players for e in players if d != e]
    if max(off_diagonal) - min(off_diagonal) > 1:
        return "d: pairs of players are not used evenly"
    if any(not 0 <= cell < n_cells for _, _, cell in games):
        return "a game has no cell"
    if len({(encoder, cell) for _, encoder, cell in games}) != len(games):
        return "e: an encoding is decoded twice"
    if len({(decoder, cell) for decoder, _, cell in games}) != len(games):
        return "f: a decoder gets a cell twice"
    cell_counts = [0] * n_cells
    for _, _, cell in games:
        cell_counts[cell] += 1
    if max(cell_counts) - min(cell_counts) > 1:
        return "g: cells are not used evenly"
    return None


def _worst_spread(blocks, n_cells):
    """The largest gap between two cells' counts after any whole block."""
    counts = [0] * n_cells
    worst = 0
    for block in blocks:
        for _, _, cell in block:
            counts[cell] += 1
        worst = max(worst, max(counts) - min(counts))
    return worst
