from minio import Minio

# 初始化客户端
client = Minio(
    "192.168.81.100:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False  # 是否使用https
)

if not client.bucket_exists("mybucket"):
    client.make_bucket("mybucket")

# 上传文件
client.fput_object(
    bucket_name="mybucket",
    object_name="images/3c08d61853765f3580216d40725a239b.jpg",  # Object名称含路径
    file_path="D:/dmlx/PycharmProjects/temp_dir/images/3c08d61853765f3580216d40725a239b.jpg",  # 上传的本地文件路径
    content_type="image/jpeg"  # MIME类型
)

# 上传后访问地址
url = f"http://192.168.81.100:9000/mybucket/images/3c08d61853765f3580216d40725a239b.jpg"
print(url)