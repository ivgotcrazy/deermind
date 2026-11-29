const mockSubmissions = [
  {
    "submission_id": "65e22def-0a55-5a27-89de-4afb263a63be",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "88353f43-4e70-5539-b08a-bbbc055a8d95",
    "task_use_ref": "5d523453-5f63-51e6-9ea8-9b336527b2b2",
    "activity_id": "dc929a76-ddd7-511b-b329-e21ab4d823a1",
    "round_id": "49b63c07-362e-5512-a70d-501939944500",
    "answer": {
      "text": "第一题是全班人数，第二题是绳长。五分之三是和全班人数比的。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T05:22:00Z",
    "event_ref": "8061703e-516a-502d-8299-12bced95f70a"
  },
  {
    "submission_id": "d958393e-69cc-5dfd-a5aa-9e83dfc2600d",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "229c43c6-005e-5ac0-95fc-a440aafa2af5",
    "task_use_ref": "96368e00-0938-562c-9999-76e5ac2ac579",
    "activity_id": "be93e7ae-0020-5e23-86a7-5116c68f07f4",
    "round_id": "14d467e7-000b-5f27-ace5-c9d921907fa3",
    "answer": {
      "text": "是 2/5。5 是总份数，2 是取出的份数。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T05:42:00Z",
    "event_ref": "caf903db-b666-502f-841a-ba4f60d41467"
  },
  {
    "submission_id": "83911e8b-3278-5b7d-a1f6-fe1fd3bc0732",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "89b36494-18dc-57f8-a911-02567af663cf",
    "task_use_ref": "e18a84d1-b194-5d19-9473-7db3f2cf15ab",
    "activity_id": "be3f656b-f54c-5f7e-bc4a-5d145923a13c",
    "round_id": "dd6cf65e-b7cb-5104-8218-294893082b51",
    "answer": {
      "text": "24 × 3/4 = 18 米，因为把全长当作整体，要求它的四分之三。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T06:02:00Z",
    "event_ref": "4b55c4c9-376d-5531-b24e-218f6c388928"
  },
  {
    "submission_id": "37630d29-040f-5b11-9a4b-d076261c7b11",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "72b4a531-a837-521b-90b8-6acc872f20c6",
    "task_use_ref": "2f70cf0b-e206-5d89-b549-ed01821bef25",
    "activity_id": "853e3bc9-1f6f-5f3c-a7c5-b29ab5e39530",
    "round_id": "4475525a-a0c1-57f5-bc70-dd590c1d4eec",
    "answer": {
      "text": "18 × 3/4，因为题目给了 18 米。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T06:22:00Z",
    "event_ref": "27fbd7a6-e18a-5822-b403-9870fd75a1fe"
  },
  {
    "submission_id": "1c8fa91e-6ce9-579a-96c3-c52e75f295e0",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "677381d1-7dc2-5cbc-9586-d09b9590bfeb",
    "task_use_ref": "6cf695f0-07f8-54b0-838c-7c41343a1dfa",
    "activity_id": "d41c220a-73da-5809-8d32-970621369590",
    "round_id": "58da40b7-809d-509d-8acd-99ff3a828f02",
    "answer": {
      "text": "原长画四份，增加量另画一份，每一份都是原长的四分之一。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T06:42:00Z",
    "event_ref": "065f5b96-87b6-5c0a-aec0-778909d78e94"
  },
  {
    "submission_id": "41fd2313-33a3-52e1-b618-3a56ade92cbe",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "469cbd88-0540-5b87-9bac-33accc828f72",
    "task_use_ref": "626d6572-6261-5bf8-acf6-65c3c708c0b1",
    "activity_id": "04b3b641-41d8-577e-ae25-87b99a6a3c04",
    "round_id": "70d05cba-abd0-5e95-8d88-775618b75484",
    "answer": {
      "text": "40 × 1/5 = 8 本，我觉得现在有 8 本。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T07:02:00Z",
    "event_ref": "d1eceded-417a-5b81-bd5f-3cb183293a60"
  },
  {
    "submission_id": "cf26329b-4845-5b46-b329-3a75d6895aed",
    "scope_id": "77874b9a-4a4f-598d-8d18-1c461e98a45e",
    "source_input_ref": "9d26bcef-a021-5345-ac29-a947b68c4012",
    "task_use_ref": "626d6572-6261-5bf8-acf6-65c3c708c0b1",
    "activity_id": "04b3b641-41d8-577e-ae25-87b99a6a3c04",
    "round_id": "70d05cba-abd0-5e95-8d88-775618b75484",
    "answer": {
      "text": "8 本是新增加的，40 + 8 = 48 本才是总数。"
    },
    "help_basis": {
      "mode": "detection",
      "external_help": "unknown"
    },
    "adoption_ref": "793346d2-b3c4-561d-affb-dfc3dcf477f0",
    "accepted_at": "2026-11-28T07:04:00Z",
    "event_ref": "d86f7e46-4a55-5c5d-ab3a-f74c9cdc0cdb"
  }
];
