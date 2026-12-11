# Nội Bài — Master Workflow

> **Trạng thái:** DRAFT — tài liệu định hướng quy trình. Chưa thu thập dữ liệu, chưa viết code và chưa tạo graph.

Tài liệu này giúp nhóm nhìn nhanh toàn bộ trình tự thực hiện project **“Thu thập dữ liệu không gian và xây dựng đồ thị mạng lưới đường lăn sân bay Nội Bài”**. Mỗi cổng `Approval` là điểm phải được Human duyệt trước khi chuyển sang bước làm thay đổi dữ liệu, code hoặc output.

## 1. Chúng ta đang ở đâu?

```mermaid
flowchart LR
    A[Define\nMục tiêu & phạm vi] --> B[Design\nTechnical Design]
    B --> C[Breakdown\nTask & tiêu chí]
    C --> D{Approval\nHuman duyệt}
    D -. Chưa duyệt .-> C
    D --> E[Build MVP]
    E --> F[Implementation]
    F --> G[Test & Debug]
    G --> H[Refactor]
    H --> I[Verify]
    I --> J[Document]
    J --> K[Commit khi được phép]

    classDef done fill:#dff7e7,stroke:#26904c,color:#143d24;
    classDef current fill:#fff0c2,stroke:#b7791f,color:#4a3200;
    classDef next fill:#e5efff,stroke:#3674c5,color:#17365f;
    classDef gate fill:#f8e4f0,stroke:#b83280,color:#4a1635;
    class A done;
    class B,C current;
    class D gate;
    class E,F,G,H,I,J,K next;
```

**Hiện tại:** mục tiêu và phạm vi sơ bộ đã chốt; Technical Design và Breakdown đang được thảo luận. Chưa được chuyển sang Build MVP.

## 2. Luồng chính của project

### Define → Design → Breakdown → Approval

| Bước | Câu hỏi cần trả lời | Kết quả cần có |
|---|---|---|
| Define | Ta xây gì và không xây gì? | Phạm vi taxiway, lớp liên quan, mục tiêu graph |
| Design | Hệ thống sẽ hoạt động thế nào? | Kiến trúc, module, data flow, Physical/Segment Graph |
| Breakdown | Chia thành việc nhỏ nào? | Task, phụ thuộc, đầu ra, test, rủi ro |
| Approval | Có được triển khai chưa? | Phạm vi và kế hoạch được Human duyệt |

### Build MVP → Implementation → Test & Debug → Refactor → Verify → Document

```mermaid
flowchart TD
    S[Scope đã được duyệt] --> R[Source survey & Data Collection]
    R --> U[Data Understanding\nSchema · CRS · license · provenance]
    U --> N[Normalize geometry\nEPSG:4326 lưu trữ\nEPSG:32648 tính khoảng cách]
    N --> P[Physical Graph\nnode = giao điểm/đầu mút\nedge = đoạn đường lăn]
    P --> SG[Segment Graph\nnode = segment\nedge = quan hệ kề nối]
    SG --> X[Export\nGeoJSON · CSV · GraphML]
    X --> Q[QC & visual inspection]
    Q --> V[Verify & document]
    Q -. lỗi .-> N

    classDef source fill:#e8f1fb,stroke:#3674c5,color:#17365f;
    classDef graph fill:#e9f7ef,stroke:#26904c,color:#143d24;
    classDef check fill:#fff0c2,stroke:#b7791f,color:#4a3200;
    class S,R,U,N source;
    class P,SG,X graph;
    class Q,V check;
```

## 3. Luồng MVP

MVP chỉ dùng một vùng taxiway nhỏ đã được duyệt để kiểm tra toàn bộ đường đi của dữ liệu.

```mermaid
flowchart LR
    A[Describe\nMô tả MVP] --> B[Generate\nTạo raw/normalized mẫu]
    B --> C[Review\nKiểm tra schema & hình học]
    C --> D[Run\nChạy pipeline mẫu]
    D --> E[Test\nTopology, ID, CRS, output]
    E --> F{Đạt?}
    F -- Không --> G[Refactor\nSửa tối thiểu]
    G --> D
    F -- Có --> H[Verify\nĐối chiếu và ghi bằng chứng]
    H --> I[Approval mở rộng]

    classDef action fill:#e5efff,stroke:#3674c5,color:#17365f;
    classDef review fill:#fff0c2,stroke:#b7791f,color:#4a3200;
    classDef finish fill:#dff7e7,stroke:#26904c,color:#143d24;
    class A,B,D,G action;
    class C,E,F review;
    class H,I finish;
```

MVP chưa dùng để khẳng định mạng khai thác thực tế của sân bay và chưa huấn luyện mô hình dự báo.

## 4. Hai biểu diễn đồ thị

```mermaid
flowchart LR
    S[Hình học taxiway đã chuẩn hóa] --> P[Physical Graph]
    P -->|mỗi edge| M[Map Matching]
    P --> T[Segment Graph]
    T --> F[Feature theo segment\nphục vụ nghiên cứu sau này]

    P1[Node: giao điểm/đầu mút] --- P2[Edge: đoạn đường lăn]
    T1[Node: segment] --- T2[Edge: quan hệ kề nối]

    classDef physical fill:#e5efff,stroke:#3674c5,color:#17365f;
    classDef segment fill:#e9f7ef,stroke:#26904c,color:#143d24;
    classDef future fill:#f8e4f0,stroke:#b83280,color:#4a1635;
    class P,P1,P2 physical;
    class T,T1,T2 segment;
    class F,M future;
```

- **Physical Graph:** giữ cấu trúc hình học và topology gốc.
- **Segment Graph:** biến mỗi segment thành một node để gom dữ liệu máy bay và xây feature theo đoạn.
- `segment_id` phải duy nhất trong một dataset version; cơ chế giữ ID qua các phiên bản sẽ được chốt sau Data Understanding.

## 5. Luồng Map Matching

```mermaid
flowchart TD
    A[Điểm máy bay\nlat/lon/timestamp] --> B[Kiểm tra schema & thời gian]
    B --> C[Lọc vùng Nội Bài]
    C --> D[Đổi tạm sang EPSG:32648]
    D --> E[Tìm edge/segment ứng viên]
    E --> F[Tính khoảng cách tới hình học]
    F --> G{Đủ điều kiện?}
    G -- Có --> H[Gán segment_id\nconfidence + distance_m]
    G -- Không --> I[unmatched\nreason]
    H --> J[Kết quả map matching\nkhông sửa raw]
    I --> J
```

Map Matching là module hỗ trợ nghiên cứu sau khi graph đã được kiểm tra; không được dùng kết quả có confidence thấp như nhãn chắc chắn.

## 6. Luồng Debugging và kiểm thử tối thiểu

```mermaid
flowchart LR
    A[Reproduce\nTái hiện lỗi] --> B[Root Cause Analysis\nThu thập bằng chứng]
    B --> C[Rank Hypotheses\nXếp hạng giả thuyết]
    C --> D[Verify\nKiểm tra giả thuyết]
    D --> E[Minimal Fix\nSửa nhỏ nhất]
    E --> F[Regression Test\nChạy lại test liên quan]
    F --> G[Verify kết quả cuối]
```

Kiểm thử tối thiểu của mỗi module gồm:

- happy path;
- biên hình học, node và segment;
- geometry rỗng, sai CRS, ID trùng hoặc thiếu;
- dữ liệu nguồn thiếu thuộc tính;
- kiểm tra hồi quy khi thay đổi quy tắc topology hoặc định danh;
- kiểm tra output và provenance.

## 7. Breakdown theo milestone

| Milestone | Nội dung | Điều kiện chuyển bước |
|---|---|---|
| M0 | Duyệt Technical Design và Breakdown | Có scope, nguồn, graph semantics, tiêu chí nghiệm thu |
| M1 | Source Survey và Data Understanding | Có bằng chứng về dữ liệu, license, schema, CRS |
| M2 | Build MVP | Một vùng nhỏ tạo được Physical/Segment Graph |
| M3 | Map Matching pilot | Có matched/unmatched, distance và confidence |
| M4 | Mở rộng toàn Nội Bài | Quy tắc topology và ID đã ổn định |
| M5 | Verify & Document | Có QC report, bản đồ, manifest và giới hạn |

## 8. Các cổng Human Approval

1. Duyệt nguồn dữ liệu, giấy phép và vùng xử lý.
2. Duyệt quy tắc tạo node, segment và quan hệ Segment Graph.
3. Duyệt MVP trước khi chạy pipeline.
4. Duyệt mở rộng từ MVP lên toàn Nội Bài.
5. Duyệt các thay đổi làm ảnh hưởng raw, graph, output hoặc tài liệu chính thức.

## 9. Tài liệu liên quan

- [Project Context](../description/PROJECT_CONTEXT.md)
- [Kế hoạch P-001](../plan/P-001_NOIBAI_TAXIWAY_GRAPH.md)
- [Technical Design index](README.md)

## 10. Việc tiếp theo

Sau khi workflow này được chấp nhận, nhóm sẽ hoàn thiện Technical Design và Breakdown thành kế hoạch triển khai cụ thể. Khi đó mới xem xét khảo sát nguồn và Data Collection; chưa có bước nào trong tài liệu này tự động cho phép tải dữ liệu hoặc viết code.
