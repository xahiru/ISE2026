package com.ebrms;

import org.hibernate.boot.model.naming.CamelCaseToUnderscoresNamingStrategy;
import org.hibernate.boot.model.naming.Identifier;
import org.hibernate.engine.jdbc.env.spi.JdbcEnvironment;

/**
 * Prefixes every table name with {@code phase5_} so integration tests use
 * dedicated tables and never read or modify the main application data.
 */
public class Phase5NamingStrategy extends CamelCaseToUnderscoresNamingStrategy {

    @Override
    public Identifier toPhysicalTableName(Identifier logicalName, JdbcEnvironment jdbcEnvironment) {
        Identifier base = super.toPhysicalTableName(logicalName, jdbcEnvironment);
        return new Identifier("phase5_" + base.getText(), base.isQuoted());
    }
}
