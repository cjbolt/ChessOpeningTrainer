import time
import argparse
import os

import chess.engine
import chess.pgn
import chess.svg
import dominate


def get_fen_position_only(full_fen):
    fen_elements = full_fen.split()
    assert len(fen_elements) == 6
    return f"{fen_elements[0]} {fen_elements[1]} {fen_elements[2]} {fen_elements[3]}"


def get_move_number(full_fen):
    fen_elements = full_fen.split()
    assert len(fen_elements) == 6
    return int(fen_elements[5])


def create_new_output_file():
    try:
        output_file = open("C:\\Users\\c_j_b\\ChessOpeningTrainer\\output.html", 'w')
    except OSError:
        raise Exception("output file error")
    return output_file


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--player", help="Analyse positions for either 'black' or 'white'")
    parser.add_argument("--input", help="Input pgn file of players games")
    parser.add_argument("--output", help="Output filename, will be created in same path as input")
    parser.add_argument("--from_move", help="Analyse positions after this move number", default=4, type=int)
    parser.add_argument("--to_move", help="Analyse positions till this move number", default=15, type=int)
    parser.add_argument("--min_positions", help="Need position to be reached this many times to include it in output",
                        default=5, type=int)
    parser.add_argument("--eval_depth", help="Evaluate to depth in ply", default=16, type=int)
    args = parser.parse_args()

    input_filepath = os.path.abspath(args.input)
    output_path = os.path.dirname(input_filepath)
    target_ply = args.to_move * 2
    analyse_for_player = chess.BLACK if args.player == "black" else chess.WHITE
    depth = args.eval_depth

    start = time.time()
    print("Starting...")

    # Stage 1, read PGN and create data structure which is a list of tuples, where:
    # (reached count, fen, dict of keys: SAN moves played at position values: move played count, reached by line)
    positions = {}
    pgn = open(input_filepath)
    pgn_read = False
    while not pgn_read:
        game = chess.pgn.read_game(pgn)
        if game:
            # Read moves to the target ply into a dict, indexed by fen, for the purpose of collating transpositions
            board = game.board()
            ply = 0
            for move in game.mainline_moves():
                if ply > target_ply or not move:
                    break
                if board.turn == analyse_for_player:
                    # only care to collect data about selected player on move positions
                    text_move = board.san(move)
                    fen = board.fen()
                    transposable_fen = get_fen_position_only(fen)
                    line = board.root().variation_san(board.move_stack)

                    # update data
                    data = positions.get(transposable_fen)
                    if not data:
                        positions[transposable_fen] = (1, fen, {text_move: 1}, None)
                    else:
                        new_count = data[0] + 1
                        moves_dict = data[2]
                        reached_by = data[3]
                        if reached_by:
                            reached_by.add(line)
                        else:
                            reached_by = {line}

                        if not moves_dict.get(text_move):
                            moves_dict[text_move] = 1
                        else:
                            count = moves_dict.get(text_move)
                            count += 1
                            moves_dict[text_move] = count
                        updated_data = (data[0]+1, data[1], moves_dict, reached_by)
                        positions[transposable_fen] = updated_data

                board.push(move)
                ply += 1
        else:
            pgn_read = True

    result = []
    for data in positions.values():
        result.append(data)
    sorted_result = sorted(result, reverse=True)

    # Stage 2, analyse this data structure from stage 1 and create HTML output summary with SVG images of the chess
    # board and best move from stockfish, with arrows showing moves tried
    output_file = create_new_output_file()
    with dominate.document(title='ChessOpeningCoach') as doc:

        engine = chess.engine.SimpleEngine.popen_uci(
            "C:\\Users\\c_j_b\\ChessOpeningTrainer\\stockfish-windows-x86-64-avx2.exe")

        num = 0
        for position in sorted_result:
            if get_move_number(position[1]) > args.from_move and position[0] > args.min_positions:
                played_moves = dict(sorted(position[2].items(), key=lambda item: item[1], reverse=True))
                doc.body.add(dominate.tags.h1(f"Position {num}"))
                doc.body.add(dominate.tags.p(f"reached {position[0]} times"))

                doc.body.add(dominate.tags.p("played moves"))
                with dominate.tags.ul() as ul:
                    for move, count in played_moves.items():
                        ul.add(dominate.tags.li(f"{move} {count}"))
                    doc.body.add(ul)

                doc.body.add(dominate.tags.p("arising from"))
                with dominate.tags.ul() as ul:
                    for line in position[3]:
                        ul.add(dominate.tags.li(f"{line}"))
                    doc.body.add(ul)

                move_arrows = []
                bd = chess.Board(position[1])
                for san_move in played_moves.keys():
                    tried_move = bd.parse_san(san_move)
                    move_arrows.append(chess.svg.Arrow(tried_move.from_square, tried_move.to_square, color="#cc000088"))

                if depth > 0:
                    info = engine.analyse(bd, chess.engine.Limit(depth=depth))
                    score = str(info["score"])
                    best_move = info["pv"][0]

                    doc.body.add(dominate.tags.p(f"eval {score}"))

                    pv_string = bd.variation_san(info["pv"])
                    doc.body.add(dominate.tags.p(f"principal variation is: {pv_string}"))

                    move_arrows.append(chess.svg.Arrow(best_move.from_square, best_move.to_square, color="#0000cccc"))

                position_svg = chess.svg.board(bd, borders=False, orientation=analyse_for_player,
                                               arrows=move_arrows, size=350)
                doc.body.add(dominate.util.raw(position_svg))
                num += 1
        engine.quit()

        output_file.write(doc.render())
    output_file.close()

    print(f'Completed in {time.time() - start:.2f}s')


