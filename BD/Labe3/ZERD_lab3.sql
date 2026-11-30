----------блок2
DECLARE
    v_count PLS_INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM user_tab_columns
    WHERE table_name = 'RESIDING'
      AND column_name = 'ID_BAS_SAL_DATE';

    IF v_count = 0 THEN
        EXECUTE IMMEDIATE
            'ALTER TABLE Residing '
            || 'ADD (id_bas_sal_date DATE)';
    END IF;
END;
/
SELECT column_name, data_type, nullable
FROM user_tab_columns
WHERE table_name = 'RESIDING'
ORDER BY column_id;
-----------


------------------------------ Блок 3

CREATE OR REPLACE TRIGGER trg_residing_date
BEFORE INSERT ON Residing
FOR EACH ROW
BEGIN
    :NEW.id_bas_sal_date := SYSDATE;
END;
/

SHOW ERRORS TRIGGER trg_residing_date;
-------------------



------------------------------------ Блок 4
SAVEPOINT test_residing_date;

INSERT INTO Residing (
    id_residing,
    id_warrant,
    id_premises,
    d_start,
    d_end,
    id_bas_sal,
    id_bas_sal_date
)
SELECT NVL(MAX(id_residing), 0) + 1,
       400,
       1,
       SYSDATE,
       NULL,
       95,
       NULL
FROM Residing;

SELECT id_residing,
       TO_CHAR(id_bas_sal_date, 'DD.MM.YYYY HH24:MI:SS')
           AS inserted_date,
       TO_CHAR(SYSDATE, 'DD.MM.YYYY HH24:MI:SS')
           AS current_date_time
FROM Residing
WHERE id_residing = (SELECT MAX(id_residing) FROM Residing);

ROLLBACK TO test_residing_date;
------------------------


---------------------------------- Блок 5
DECLARE
    v_count PLS_INTEGER;
    v_start NUMBER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM user_sequences
    WHERE sequence_name = 'SEQ_SETTLING';

    IF v_count = 0 THEN
        SELECT NVL(MAX(id_settling), 0) + 1
        INTO v_start
        FROM Settling;

        EXECUTE IMMEDIATE
            'CREATE SEQUENCE seq_settling START WITH '
            || TO_CHAR(v_start, 'FM99999999999999999990')
            || ' INCREMENT BY 1 NOCYCLE';
    END IF;
END;
/
-------------------------------

----------------------------------- Блок6

CREATE OR REPLACE TRIGGER trg_settling_id
BEFORE INSERT ON Settling
FOR EACH ROW
BEGIN
    :NEW.id_settling := seq_settling.NEXTVAL;
END;
/

SHOW ERRORS TRIGGER trg_settling_id;
----------------------------------------------------


-----------------------------блок 7

VARIABLE test_settling_id NUMBER

SAVEPOINT test_settling_id;

INSERT INTO Settling (id_e, d_start)
VALUES ('test_sequence', SYSDATE)
RETURNING id_settling INTO :test_settling_id;

SELECT id_settling, id_e, d_start
FROM Settling
WHERE id_settling = :test_settling_id;

ROLLBACK TO test_settling_id;
------------------------------



-----------------блок 8
CREATE OR REPLACE FUNCTION free_rooms_count (
    p_id_building IN Building.id_building%TYPE,
    p_on_date IN DATE
) RETURN NUMBER
IS
    v_exists PLS_INTEGER;
    v_count PLS_INTEGER;
BEGIN
    IF p_id_building IS NULL OR p_on_date IS NULL THEN
        RAISE_APPLICATION_ERROR(-20011,
            'Укажите здание и дату');
    END IF;

    SELECT COUNT(*) INTO v_exists
    FROM Building
    WHERE id_building = p_id_building;

    IF v_exists = 0 THEN
        RAISE_APPLICATION_ERROR(-20012,
            'Здание не найдено');
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM Premises p
    WHERE p.id_building = p_id_building
      AND p.p_d_start <= p_on_date
      AND NOT EXISTS (
          SELECT 1
          FROM Residing r
          WHERE r.id_premises = p.id_premises
            AND r.d_start <= p_on_date
            AND (
                r.d_end IS NULL
                OR p_on_date < r.d_end
            )
      );

    RETURN v_count;
END;
/

SHOW ERRORS FUNCTION free_rooms_count;
-------------------------------------------------------

------------------------------------------------------- Блок 9
SELECT 17 AS building_id,
       DATE '2011-08-01' AS on_date,
       free_rooms_count(
           17, DATE '2011-08-01'
       ) AS free_count
FROM dual

UNION ALL

SELECT 17,
       DATE '2011-09-16',
       free_rooms_count(17, DATE '2011-09-16')
FROM dual

UNION ALL

SELECT 17,
       DATE '2011-09-30',
       free_rooms_count(17, DATE '2011-09-30')
FROM dual

UNION ALL

SELECT 18,
       DATE '2011-09-16',
       free_rooms_count(18, DATE '2011-09-16')
FROM dual;
------------------------------------------

------------------------------------------------------------------------------- Блок 10
CREATE OR REPLACE PROCEDURE settle_person (
    p_id_e IN Settling.id_e%TYPE,
    p_id_building IN Building.id_building%TYPE,
    p_id_bas_sal IN Residing.id_bas_sal%TYPE,
    p_room OUT NUMBER
)
IS
    v_now DATE;
    v_room Premises.id_premises%TYPE;
    v_warrant Warrant.id_warrant%TYPE;
    v_settling Settling.id_settling%TYPE;
    v_residing Residing.id_residing%TYPE;
    v_exists PLS_INTEGER;
BEGIN
    SAVEPOINT sp_settle_person;
    p_room := NULL;

    IF TRIM(p_id_e) IS NULL
       OR p_id_building IS NULL
       OR p_id_bas_sal IS NULL THEN
        RAISE_APPLICATION_ERROR(-20001,
            'Заполните человека, здание и id_bas_sal');
    END IF;

    LOCK TABLE Settling, Warrant, Residing
        IN EXCLUSIVE MODE NOWAIT;

    v_now := SYSDATE;

    SELECT COUNT(*) INTO v_exists
    FROM Building
    WHERE id_building = p_id_building;

    IF v_exists = 0 THEN
        RAISE_APPLICATION_ERROR(-20003,
            'Здание не найдено');
    END IF;

    SELECT MIN(p.id_premises) INTO v_room
    FROM Premises p
    WHERE p.id_building = p_id_building
      AND p.p_d_start <= v_now
      AND NOT EXISTS (
          SELECT 1
          FROM Residing r
          WHERE r.id_premises = p.id_premises
            AND (r.d_end IS NULL OR r.d_end > v_now)
      );

    IF v_room IS NULL THEN
        RAISE_APPLICATION_ERROR(-20002,
            'Свободной комнаты нет');
    END IF;

    UPDATE Residing r
    SET d_end = v_now
    WHERE r.d_start <= v_now
      AND (r.d_end IS NULL OR r.d_end > v_now)
      AND r.id_warrant IN (
          SELECT w.id_warrant
          FROM Warrant w
          JOIN Settling s
            ON s.id_settling = w.id_settling
          WHERE s.id_e = TRIM(p_id_e)
      );

    SELECT NVL(MAX(id_warrant), 0) + 1
    INTO v_warrant
    FROM Warrant;

    INSERT INTO Settling (id_e, d_start)
    VALUES (TRIM(p_id_e), v_now)
    RETURNING id_settling INTO v_settling;

    IF v_settling <= v_warrant THEN
        RAISE_APPLICATION_ERROR(-20004,
            'Проверьте sequence: id_settling <= id_warrant');
    END IF;

    INSERT INTO Warrant
        (id_warrant, id_building, id_settling)
    VALUES
        (v_warrant, p_id_building, v_settling);

    SELECT NVL(MAX(id_residing), 0) + 1
    INTO v_residing
    FROM Residing;

    INSERT INTO Residing (
        id_residing, id_warrant, id_premises,
        d_start, d_end, id_bas_sal
    )
    VALUES (
        v_residing, v_warrant, v_room,
        v_now, NULL, p_id_bas_sal
    );

    p_room := v_room;

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK TO sp_settle_person;
        RAISE;
END;
/

SHOW ERRORS PROCEDURE settle_person;
-----------------------------------------------------------------

----------------------------------------------------------------------- Блок 11
SET SERVEROUTPUT ON

SAVEPOINT test_move;

DECLARE
    v_room NUMBER;
BEGIN
    settle_person('LAB4_TEST', 17, 95, v_room);

    DBMS_OUTPUT.PUT_LINE(
        'Первая комната: ' || v_room
    );
END;
/

SELECT s.id_e,
       r.id_residing,
       r.id_premises,
       r.d_start,
       r.d_end
FROM Residing r
JOIN Warrant w
    ON w.id_warrant = r.id_warrant
JOIN Settling s
    ON s.id_settling = w.id_settling
WHERE s.id_e = 'LAB4_TEST'
ORDER BY r.id_residing;
--------------------------------------------------------------------------

-- ------------------------------------------------------Блок 12

DECLARE
    v_room NUMBER;
BEGIN
    settle_person('LAB4_TEST', 17, 95, v_room);

    DBMS_OUTPUT.PUT_LINE(
        'Новая комната: ' || v_room
    );
END;
/

SELECT s.id_e,
       r.id_residing,
       r.id_premises,
       TO_CHAR(
           r.d_start,
           'DD.MM.YYYY HH24:MI:SS'
       ) AS date_start,
       TO_CHAR(
           r.d_end,
           'DD.MM.YYYY HH24:MI:SS'
       ) AS date_end
FROM Residing r
JOIN Warrant w
    ON w.id_warrant = r.id_warrant
JOIN Settling s
    ON s.id_settling = w.id_settling
WHERE s.id_e = 'LAB4_TEST'
ORDER BY r.id_residing;

ROLLBACK TO test_move;
-------------------------------------------------------------------


------------------------- Блок 13

SET SERVEROUTPUT ON
SAVEPOINT test_no_room;

INSERT INTO Residing (
    id_residing,
    id_warrant,
    id_premises,
    d_start,
    d_end,
    id_bas_sal
)
SELECT b.max_id
           + ROW_NUMBER() OVER (ORDER BY p.id_premises),
       405,
       p.id_premises,
       SYSDATE,
       NULL,
       95
FROM Premises p
CROSS JOIN (
    SELECT NVL(MAX(id_residing), 0) AS max_id
    FROM Residing
) b
WHERE p.id_building = 18;

DECLARE
    v_room NUMBER;
    v_before NUMBER;
    v_after NUMBER;
BEGIN
    SELECT COUNT(*) INTO v_before
    FROM Residing;

    BEGIN
        settle_person('1', 18, 95, v_room);

        RAISE_APPLICATION_ERROR(-20999,
            'Проверка не пройдена: ожидался отказ');

    EXCEPTION
        WHEN OTHERS THEN
            IF SQLCODE != -20002 THEN
                RAISE;
            END IF;

            DBMS_OUTPUT.PUT_LINE(SQLERRM);
    END;

    SELECT COUNT(*) INTO v_after
    FROM Residing;

    DBMS_OUTPUT.PUT_LINE(
        'Строк до: ' || v_before
        || '; после: ' || v_after
    );
END;
/

SELECT id_residing, id_premises, d_end
FROM Residing
WHERE id_residing = 306;


ROLLBACK TO test_no_room;
---------------------------------------------


----------------------------- Блок 14

DECLARE
    v_count PLS_INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM user_tab_columns
    WHERE table_name = 'WARRANT'
      AND column_name = 'KOL_WAR';

    IF v_count = 0 THEN
        EXECUTE IMMEDIATE
            'ALTER TABLE Warrant '
            || 'ADD (Kol_war NUMBER DEFAULT 0 NOT NULL)';
    END IF;
END;
/
------------------------------------------------------

-- ----------------------------------------------------------------------------Блок 15

CREATE OR REPLACE TRIGGER trg_settling_kol_war
AFTER INSERT ON Settling
FOR EACH ROW
BEGIN
    UPDATE Warrant
    SET Kol_war = NVL(Kol_war, 0) + 1
    WHERE id_settling = :NEW.id_settling;
END;
/

SHOW ERRORS TRIGGER trg_settling_kol_war;
--------------------------------------------------------------------------------


------------------------------------------------------- Блок 16

VARIABLE counter_test_id NUMBER

SAVEPOINT test_kol_war;

SELECT id_warrant, id_settling, Kol_war
FROM Warrant
ORDER BY id_warrant;

INSERT INTO Settling (id_e, d_start)
VALUES ('LAB4_COUNTER', SYSDATE)
RETURNING id_settling INTO :counter_test_id;

SELECT :counter_test_id AS new_settling,
       COUNT(*) AS linked_warrants
FROM Warrant
WHERE id_settling = :counter_test_id;

SELECT id_warrant, id_settling, Kol_war
FROM Warrant
ORDER BY id_warrant;

ROLLBACK TO test_kol_war;
---------------------------------------------------------------

