NEW = {
    "roll_no": "CS-999",
    "name": "Test Person",
    "email": "test.person@example.edu",
    "department": "Computer Science",
}


def test_list_and_search(client):
    page = client.get("/students/?q=mei").data
    assert b"Mei Lin" in page
    assert b"Amina Yusuf" not in page


def test_add_student(admin):
    page = admin.post("/students/new", data=NEW, follow_redirects=True).data
    assert b"Added Test Person." in page
    assert b"CS-999" in page


def test_duplicate_roll_number_is_rejected(admin):
    page = admin.post("/students/new", data={**NEW, "roll_no": "cs-101"}).data
    assert b"already in use" in page


def test_missing_field_is_rejected(admin):
    page = admin.post("/students/new", data={**NEW, "name": "  "}).data
    assert b"All fields are required." in page


def test_edit_student(admin):
    page = admin.post("/students/1/edit", data=NEW, follow_redirects=True).data
    assert b"Student updated." in page
    assert b"Test Person" in page


def test_delete_student_removes_enrolments(admin):
    admin.post("/students/1/delete")
    assert admin.get("/students/1").status_code == 404
    assert b"Amina Yusuf" not in admin.get("/courses/1").data


def test_names_are_escaped(admin):
    script = "<script>alert(1)</script>"
    admin.post("/students/new", data={**NEW, "name": script})
    assert script.encode() not in admin.get("/students/").data
