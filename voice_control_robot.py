import whisper
import pyaudio
import wave
import numpy as np
import openai
import time
import os
import json
from gpiozero import Button
from kortex_api.autogen.client_stubs.BaseClientRpc import BaseClient
from kortex_api.autogen.client_stubs.BaseCyclicClientRpc import BaseCyclicClient
from kortex_api.autogen.messages import Session_pb2
from kortex_api.autogen.messages import Base_pb2
from kortex_api.autogen.messages import Common_pb2
import grpc

# 设置OpenAI API密钥
openai.api_key = "your_openai_api_key_here"  # 请替换为你的API密钥

# Whisper模型加载
model = whisper.load_model("base")  # 可以选择其他模型如small, medium等

# 录音参数
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1024
RECORD_SECONDS = 5  # 录音时长，可以根据需要调整

# GPIO按钮设置（假设连接到GPIO 17）
button = Button(17)  # 调整引脚号根据实际连接

# Kinova Gen3连接参数
IP_ADDRESS = "192.168.1.10"  # 替换为机械臂的IP地址
PORT = 10000

def connect_to_robot():
    # 创建gRPC通道
    channel = grpc.insecure_channel(f"{IP_ADDRESS}:{PORT}")
    
    # 创建客户端
    base = BaseClient(channel)
    base_cyclic = BaseCyclicClient(channel)
    
    return base, base_cyclic

def control_robot(action_json):
    try:
        base, base_cyclic = connect_to_robot()
        
        # 解析动作
        action = json.loads(action_json)
        
        if action["type"] == "joint_move":
            # 关节运动
            joint_angles = action["joints"]  # 度数
            command = Base_pb2.Action()
            command.name = "Joint Move"
            command.application_data = ""
            
            joint_angles_deg = [angle * (180.0 / 3.14159) for angle in joint_angles]  # 弧度转度
            
            for i, angle in enumerate(joint_angles_deg):
                joint = command.reach_joint_angles.joint_angles.joint_angles.add()
                joint.joint_identifier = i
                joint.value = angle
            
            base.ExecuteAction(command)
            
        elif action["type"] == "cartesian_move":
            # 笛卡尔运动
            pose = action["pose"]  # [x, y, z, rx, ry, rz]
            command = Base_pb2.Action()
            command.name = "Cartesian Move"
            command.application_data = ""
            
            command.reach_pose.target_pose.x = pose[0]
            command.reach_pose.target_pose.y = pose[1]
            command.reach_pose.target_pose.z = pose[2]
            command.reach_pose.target_pose.theta_x = pose[3]
            command.reach_pose.target_pose.theta_y = pose[4]
            command.reach_pose.target_pose.theta_z = pose[5]
            
            base.ExecuteAction(command)
            
        elif action["type"] == "gripper_action":
            # 夹爪动作
            gripper_command = Base_pb2.GripperCommand()
            gripper_command.mode = Base_pb2.GRIPPER_POSITION
            gripper_command.gripper.finger.add()
            gripper_command.gripper.finger[0].finger_identifier = 1
            gripper_command.gripper.finger[0].value = action["gripper_position"]  # 0-1
            
            base.SendGripperCommand(gripper_command)
            
        print(f"执行动作: {action}")
        
    except Exception as e:
        print(f"控制机械臂失败: {e}")

def record_audio():
    audio = pyaudio.PyAudio()
    stream = audio.open(format=FORMAT, channels=CHANNELS,
                        rate=RATE, input=True,
                        frames_per_buffer=CHUNK)
    
    print("开始录音...")
    frames = []
    
    for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
        data = stream.read(CHUNK)
        frames.append(data)
    
    print("录音结束")
    stream.stop_stream()
    stream.close()
    audio.terminate()
    
    return frames

def save_audio(frames, filename="temp.wav"):
    audio = pyaudio.PyAudio()
    wf = wave.open(filename, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(audio.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))
    wf.close()

def transcribe_audio(filename):
    result = model.transcribe(filename)
    return result["text"]

def process_with_llm(text):
    prompt = f"""
    基于以下语音指令，分析Kinova Gen3机械臂的操作需求，并给出控制策略。
    指令: {text}
    
    请分析指令中涉及的动作，如翻转、抓取等高难度动作。
    给出具体的控制策略，以JSON格式输出，包括：
    - type: "joint_move" 或 "cartesian_move" 或 "gripper_action"
    - 对于joint_move: joints (7个关节的角度，弧度)
    - 对于cartesian_move: pose (x,y,z,rx,ry,rz)
    - 对于gripper_action: gripper_position (0-1)
    
    只输出JSON，不要其他文字。
    """
    
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "你是一个Kinova Gen3机械臂控制专家，输出JSON格式的控制指令。"},
            {"role": "user", "content": prompt}
        ]
    )
    
    return response.choices[0].message.content.strip()

def on_button_press():
    print("按钮按下，开始录音")
    frames = record_audio()
    save_audio(frames)
    
    # 语音转文字
    text = transcribe_audio("temp.wav")
    print(f"识别结果: {text}")
    
    # 大模型处理
    strategy = process_with_llm(text)
    print(f"控制策略: {strategy}")
    
    # 执行控制
    control_robot(strategy)
    
    # 清理临时文件
    os.remove("temp.wav")

def main():
    print("语音控制Kinova Gen3机械臂系统启动")
    print("按下GPIO按钮开始录音")
    
    # 绑定按钮事件
    button.when_pressed = on_button_press
    
    # 保持程序运行
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()