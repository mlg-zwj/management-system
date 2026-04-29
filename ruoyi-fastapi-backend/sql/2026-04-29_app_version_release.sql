CREATE TABLE IF NOT EXISTS app_version_release (
    id BIGSERIAL PRIMARY KEY,
    app_code VARCHAR(64) NOT NULL,
    platform VARCHAR(16) NOT NULL,
    version_name VARCHAR(64) NOT NULL,
    version_code INTEGER NOT NULL,
    release_notes TEXT NULL,
    download_url VARCHAR(500) NULL,
    install_url VARCHAR(500) NULL,
    is_published CHAR(1) NOT NULL DEFAULT 'N',
    published_at TIMESTAMP NULL,
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    remark VARCHAR(500) NULL,
    CONSTRAINT ck_app_version_release_platform CHECK (platform IN ('android', 'ios')),
    CONSTRAINT ck_app_version_release_published CHECK (is_published IN ('Y', 'N')),
    CONSTRAINT ck_app_version_release_version_code CHECK (version_code > 0)
);

CREATE INDEX IF NOT EXISTS idx_app_version_release_lookup
ON app_version_release (app_code, platform, is_published, version_code DESC, published_at DESC);

INSERT INTO app_version_release (
    app_code,
    platform,
    version_name,
    version_code,
    release_notes,
    download_url,
    install_url,
    is_published,
    published_at,
    remark
) VALUES (
    '__UNI__502F1B1',
    'android',
    '1.2.3',
    10203,
    '修复若干问题',
    'https://your-domain/app/android/__UNI__502F1B1__20260426095437.apk',
    NULL,
    'Y',
    CURRENT_TIMESTAMP,
    '示例数据，执行时按真实域名修改'
),
(
    '__UNI__502F1B1',
    'ios',
    '1.2.3',
    10203,
    '修复若干问题',
    'https://your-domain/app/ios/mes-app-1.2.3.ipa',
    'itms-services://?action=download-manifest&url=https://your-domain/app/ios/mes-app-1.2.3.plist',
    'Y',
    CURRENT_TIMESTAMP,
    '示例数据，执行时按真实域名修改'
);
