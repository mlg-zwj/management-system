import psycopg2

conn = psycopg2.connect(host='192.168.3.178', port=5432, user='postgres', password='123', dbname='postgres')
conn.autocommit = True
cur = conn.cursor()

cur.execute('ALTER TABLE sys_notice ALTER COLUMN notice_title TYPE VARCHAR(255);')

cur.execute("SELECT column_name, data_type, character_maximum_length FROM information_schema.columns WHERE table_name='sys_notice' AND column_name='notice_title';")
row = cur.fetchone()
print('notice_title After:', row)

cur.close()
conn.close()
print('Done!')
