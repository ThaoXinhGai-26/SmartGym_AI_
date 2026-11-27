from assistant.knowledge import build_index


if __name__ == "__main__":
    result = build_index()
    print(f"Đã lập chỉ mục {result['chunks']} đoạn từ {result['files']} tệp nguồn.")
