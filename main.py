import gc
import time
import argparse
import os
import chess
import chess.pgn
import chess.engine
import subprocess
import datetime


def parse_training_entry(training_line):
    tokens = training_line.split('|')
    assert len(tokens) == 3
    return {"fen": tokens[0], "score": int(tokens[1])}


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
        output_file = open("C:\\Users\\c_j_b\\ChessOpeningTrainer\\output.txt", 'w')
    except OSError:
        raise Exception("output file error")
    return output_file


def clean_folder(temp_folder_path):
    for filename in os.listdir(temp_folder_path):
        file_path = os.path.join(temp_folder_path, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.remove(file_path)
        except Exception as e:
            print('Failed to delete %s. Reason: %s' % (file_path, e))


def prepare_folder(path):
    if os.path.exists(path):
        clean_folder(path)
    else:
        os.mkdir(path)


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

    engine = chess.engine.SimpleEngine.popen_uci(
        "C:\\Users\\c_j_b\\ChessOpeningTrainer\\stockfish-windows-x86-64-avx2.exe")
    for position in sorted_result:
        if get_move_number(position[1]) > 4 and position[0] > 5:
            played = dict(sorted(position[2].items(), key=lambda item: item[1], reverse=True))
            output_file.writelines(f"fen {position[1]}\nreached {position[0]}\n{played}\n")

            bd = chess.Board(position[1])
            output_file.writelines(str(bd)+"\n")

            info = engine.analyse(bd, chess.engine.Limit(depth=24))
            score = str(info["score"])
            #pv = str(info["pv"])
            best = bd.san(info["pv"][0])
            output_file.writelines(f"Stockfish says {score}\nbest_move {best}\n\n")
    engine.quit()

    output_file.close()
    # if args.mode:
    #     if "preprocess" in args.mode:
    #         output_filepath = os.path.join(output_path, args.output)
    #         if os.path.exists(output_filepath):
    #             raise Exception(f"output file exists at {output_filepath}")
    #         pre_process_single_file(input_filepath, output_filepath)
    #     elif "rationalise" in args.mode:
    #         output_folder = os.path.join(output_path, args.output)
    #         rationalise(input_filepath, output_folder)
    #     elif "bullet" in args.mode:
    #         output_folder = os.path.join(output_path, args.output)
    #         bullet(input_filepath, output_folder)
    #     elif "remove_draws" in args.mode:
    #         filter_draws_out(input_filepath)
    #     else:
    #         print(f"unknown mode {args.mode} specified, exiting")
    # else:
    #     print("no mode specified, exiting")

    print(f'Completed in {time.time() - start:.2f}s')


