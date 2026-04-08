BEGIN;

CREATE OR REPLACE FUNCTION notify_work_order_generated() RETURNS trigger AS $$
BEGIN
    IF COALESCE(NEW.is_deleted, 0) = 0 THEN
        PERFORM pg_notify(
            'work_order_generated',
            json_build_object(
                'id', NEW.id,
                'order_no', NEW.order_no
            )::text
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_notify_work_order_generated ON work_order;

CREATE TRIGGER trg_notify_work_order_generated
AFTER INSERT ON work_order
FOR EACH ROW
EXECUTE FUNCTION notify_work_order_generated();

COMMIT;
