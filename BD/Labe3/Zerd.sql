SELECT table_name,
       column_name,
       data_type,
       nullable
FROM user_tab_columns
WHERE table_name IN ('RESIDING', 'WARRANT', 'SETTLING', 'PREMISES')
ORDER BY table_name, column_id;


