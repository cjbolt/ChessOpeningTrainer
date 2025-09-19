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
    parser.add_argument("--mode", help="can be 'preprocess' or 'rationalise'")
    parser.add_argument("--input", help="Input file to check for duplicates, relative path to cwd")
    parser.add_argument("--output", help="Output filename, will be created in same path as input")
    args = parser.parse_args()

    input_filepath = os.path.abspath(args.input)
    output_path = os.path.dirname(input_filepath)

    start = time.time()
    print("Starting...")

    positions = {}
    pgn = open(input_filepath)
    pgn_read = False
    while not pgn_read:
        game = chess.pgn.read_game(pgn)
        if game:
            # Read first 20 moves into a dictionary of fens with move taken, etc
            board = game.board()
            ply = 1
            for move in game.mainline_moves():
                if ply == 31 or not move:
                    break
                if board.turn == chess.BLACK:
                    # only care to collect data about black to move positions
                    text_move = board.san(move)
                    fen = board.fen()
                    transposable_fen = get_fen_position_only(fen)

                    # update data
                    data = positions.get(transposable_fen)
                    if not data:
                        data = {}
                        data["reached"] = 1
                        data["moves_played"] = {text_move: 1}
                        data["fen"] = fen
                    else:
                        data['reached'] += 1
                        moves_dict = data["moves_played"]
                        if not moves_dict.get(text_move):
                            moves_dict[text_move] = 1
                        else:
                            count = moves_dict.get(text_move)
                            count += 1
                            moves_dict[text_move] = count
                    positions[transposable_fen] = data

                board.push(move)
                ply += 1
        else:
            pgn_read = True

    result = []
    for data in positions.values():
        result.append((data["reached"], data["fen"], data["moves_played"]))
    sorted_result = sorted(result, reverse=True)

    output_file = create_new_output_file()

    with dominate.document(title='ChessOpeningCoach') as doc:

        engine = chess.engine.SimpleEngine.popen_uci(
            "C:\\Users\\c_j_b\\ChessOpeningTrainer\\stockfish-windows-x86-64-avx2.exe")

        for position in sorted_result:
            if get_move_number(position[1]) > 4 and position[0] > 5:
                played = dict(sorted(position[2].items(), key=lambda item: item[1], reverse=True))
                doc.body.add(dominate.tags.p(f"reached {position[0]}"))
                doc.body.add(dominate.tags.p(f"played moves {played}"))

                bd = chess.Board(position[1])
                info = engine.analyse(bd, chess.engine.Limit(depth=16))
                score = str(info["score"])
                pv = str(info["pv"])
                best_move = info["pv"][0]

                doc.body.add(dominate.tags.p(f"eval {score}"))
                position_svg = chess.svg.board(
                    bd,
                    borders=False,
                    orientation=chess.BLACK,
                    arrows=[chess.svg.Arrow(best_move.from_square, best_move.to_square, color="#0000cccc")],
                    size=350
                )
                doc.body.add(dominate.util.raw(position_svg))
                doc.body.add(dominate.tags.p(f"principal variation {pv}"))
        engine.quit()

        output_file.write(doc.render())

    output_file.close()

    print(f'Completed in {time.time() - start:.2f}s')


