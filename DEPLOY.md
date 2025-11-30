# 오디오 스템 분리기 배포 가이드

이 가이드는 Docker를 사용하여 오디오 스템 분리기 서비스를 배포하는 방법을 설명합니다.

## 사전 요구 사항

- 시스템에 [Docker](https://www.docker.com/get-started)가 설치되어 있어야 합니다.
- [Docker Compose](https://docs.docker.com/compose/install/)가 설치되어 있어야 합니다 (보통 Docker Desktop에 포함되어 있습니다).

## 설정

`config.json` 파일에서 결과물 보관 정책을 설정할 수 있습니다:

```json
{
    "retention_minutes": 30,
    "cleanup_interval_seconds": 60
}
```

- `retention_minutes`: 분리된 스템 파일을 삭제하기 전까지 보관할 시간(분)입니다.
- `cleanup_interval_seconds`: 서버가 삭제할 오래된 파일이 있는지 확인하는 주기(초)입니다.

## 배포 단계 (소스 코드 이용)

1.  **Docker Compose로 빌드 및 실행**

    프로젝트 폴더에서 터미널을 열고 다음 명령어를 실행합니다:

    ```bash
    docker-compose up --build -d
    ```

    - `--build`: 코드 변경 사항을 포함하여 이미지를 새로 빌드합니다.
    - `-d`: 컨테이너를 백그라운드 모드로 실행합니다.

2.  **서비스 접속**

    웹 브라우저를 열고 다음 주소로 접속합니다:

    [http://localhost:8000](http://localhost:8000)

3.  **로그 확인**

    서버 로그(자동 삭제 기록 포함)를 확인하려면:

    ```bash
    docker-compose logs -f
    ```

4.  **서비스 중지**

    서버를 중지하려면:

    ```bash
    docker-compose down
    ```



## 대안: 오프라인 배포 (이미지 파일 전송)

로컬 컴퓨터에서 이미지를 빌드한 후 서버로 파일만 옮겨서 실행하고 싶은 경우(예: 서버 인터넷이 느리거나 빌드 도구가 없는 경우):

1.  **이미지 빌드 및 저장 (내 컴퓨터)**
    ```bash
    # 이미지 빌드
    docker build -t stem-separator .

    # 이미지를 파일로 저장
    docker save -o stem-image.tar stem-separator
    ```

2.  **파일 전송**
    `stem-image.tar` 파일과 `docker-compose.yml` 파일을 서버로 복사합니다.

3.  **불러오기 및 실행 (서버)**
    ```bash
    # 이미지 파일 불러오기
    docker load -i stem-image.tar

    # 불러온 이미지로 실행
    # 주의: docker-compose.yml 파일에서 'build: .' 대신 'image: stem-separator'를 사용하도록 수정해야 할 수 있습니다.
    # 혹은 간단하게 다음 명령어로 바로 실행할 수도 있습니다:
    docker run -d -p 8000:8000 -v ./uploads:/app/uploads -v ./results:/app/results stem-separator
    ```

## 참고 사항

- **첫 실행**: 처음 분리 작업을 실행할 때 Demucs 모델(`htdemucs` 또는 `htdemucs_6s`)을 자동으로 다운로드합니다. 인터넷 속도에 따라 몇 분 정도 걸릴 수 있습니다.
- **저장소**: 업로드된 파일은 `uploads/`에, 결과물은 `results/`에 저장됩니다. 이 폴더들은 컨테이너와 연결(mount)되어 있어 컨테이너를 재시작해도 데이터가 유지됩니다 (자동 삭제 로직에 의해 삭제되기 전까지).
