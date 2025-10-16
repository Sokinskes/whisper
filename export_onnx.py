
import sys
import os
import argparse
import warnings
import whisper
import onnx
from onnxsim import simplify
import torch
import numpy as np

if hasattr(torch.backends, "cuda") and hasattr(torch.backends.cuda, "sdpa"):
    torch.backends.cuda.sdpa.allow_flash = False
    torch.backends.cuda.sdpa.allow_math = True
    torch.backends.cuda.sdpa.allow_mem_efficient = False

warnings.filterwarnings("ignore", category=UserWarning)



def setup_model(model_type):
    model = whisper.load_model(model_type).to('cpu')
    model.requires_grad_(False)
    model.eval()
    return model


def setup_data(model, n_mels):
    sample_rate = 16000
    audio_array = np.random.randn(1, 40 * sample_rate).astype(np.float32)
    audio = whisper.pad_or_trim(audio_array.flatten())
    x_mel = whisper.log_mel_spectrogram(audio, n_mels=n_mels).unsqueeze(0)
    encoder_output = model.encoder(x_mel)
    max_tokens = 12
    x_tokens = torch.randint(0, 100, (1, max_tokens), dtype=torch.long)
    return x_mel, encoder_output, x_tokens


def simplify_onnx_model(model_path):
    original_model = onnx.load(model_path)
    simplified_model, check = simplify(original_model)
    onnx.save(simplified_model, model_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Export Whisper ONNX model', add_help=True)
    parser.add_argument('--model_type', type=str, required=True, default='base',
                        help='Model type, e.g. tiny, base, small, medium, large...')
    parser.add_argument('--n_mels', type=int, required=False, default=80, help='Number of mels')
    parser.add_argument('--output_dir', type=str, required=False, default='../model', help='Output directory for ONNX models')
    args = parser.parse_args()

    print('Whisper available_models:', whisper.available_models())
    model = setup_model(args.model_type)
    x_mel, encoder_output, x_tokens = setup_data(model, args.n_mels)

    os.makedirs(args.output_dir, exist_ok=True)
    save_encoder_model_path = os.path.join(args.output_dir, f"whisper_encoder_{args.model_type}.onnx")
    save_decoder_model_path = os.path.join(args.output_dir, f"whisper_decoder_{args.model_type}.onnx")

    try:
        torch.onnx.export(
            model.encoder,
            (x_mel),
            save_encoder_model_path,
            input_names=["x"],
            output_names=["out"],
            opset_version=14
        )
        simplify_onnx_model(save_encoder_model_path)
        onnx.checker.check_model(onnx.load(save_encoder_model_path))
        print(f"\nEncoder model saved and checked: {save_encoder_model_path}")
    except Exception as e:
        print(f"Encoder model export failed: {e}")

    try:
        torch.onnx.export(
            model.decoder,
            (x_tokens, encoder_output),
            save_decoder_model_path,
            input_names=["tokens", "audio"],
            output_names=["out"],
            opset_version=12
        )
        simplify_onnx_model(save_decoder_model_path)
        onnx.checker.check_model(onnx.load(save_decoder_model_path))
        print(f"Decoder model saved and checked: {save_decoder_model_path}")
    except Exception as e:
        print(f"Decoder model export failed: {e}")