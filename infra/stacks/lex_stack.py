"""Lex V2 infrastructure stack: Bot, Intents, Slots."""

from aws_cdk import (
    Stack,
    aws_lex as lex,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
    CfnOutput,
)
from constructs import Construct


class LexStack(Stack):
    """Creates Lex V2 bot for appointment scheduling."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        check_availability_function: lambda_.Function,
        book_appointment_function: lambda_.Function,
        cancel_reschedule_function: lambda_.Function,
        faq_function: lambda_.Function,
        config_table: dynamodb.Table,
        **kwargs  # type: ignore
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create Lex Bot IAM Role
        bot_role = iam.Role(
            self,
            "LexBotRole",
            assumed_by=iam.ServicePrincipal("lexv2.amazonaws.com"),
        )

        # Grant Lex permission to invoke Lambda functions
        check_availability_function.grant_invoke(bot_role)
        book_appointment_function.grant_invoke(bot_role)
        cancel_reschedule_function.grant_invoke(bot_role)
        faq_function.grant_invoke(bot_role)

        # Grant Lex permission to read config
        config_table.grant_read_data(bot_role)

        # Lex V2 Bot
        bot = lex.CfnBot(
            self,
            "BizSchedulerBot",
            name="BizSchedulerBot",
            role_arn=bot_role.role_arn,
            data_privacy={"ChildDirected": False},
            idle_session_ttl_in_seconds=300,
            bot_locales=[
                lex.CfnBot.BotLocaleProperty(
                    locale_id="en_US",
                    nlu_confidence_threshold=0.4,
                    voice_settings=lex.CfnBot.VoiceSettingsProperty(
                        voice_id="Joanna",  # AWS Polly voice
                    ),
                    intents=[
                        # Book Appointment Intent
                        lex.CfnBot.IntentProperty(
                            name="BookAppointment",
                            description="Book a new appointment",
                            sample_utterances=[
                                lex.CfnBot.SampleUtteranceProperty(
                                    utterance="I'd like to schedule an appointment"
                                ),
                                lex.CfnBot.SampleUtteranceProperty(
                                    utterance="I need to book an appointment"
                                ),
                                lex.CfnBot.SampleUtteranceProperty(
                                    utterance="Can I make an appointment"
                                ),
                                lex.CfnBot.SampleUtteranceProperty(
                                    utterance="Book an appointment"
                                ),
                                lex.CfnBot.SampleUtteranceProperty(
                                    utterance="Schedule a {ServiceType}"
                                ),
                            ],
                            intent_closing_setting=lex.CfnBot.IntentClosingSettingProperty(
                                closing_response=lex.CfnBot.ResponseSpecificationProperty(
                                    message_groups_list=[
                                        lex.CfnBot.MessageGroupProperty(
                                            message=lex.CfnBot.MessageProperty(
                                                plain_text_message=lex.CfnBot.PlainTextMessageProperty(
                                                    value="Your appointment has been scheduled. Have a great day!"
                                                )
                                            )
                                        )
                                    ]
                                )
                            ),
                            slot_priorities=[
                                lex.CfnBot.SlotPriorityProperty(
                                    priority=1, slot_name="ServiceType"
                                ),
                                lex.CfnBot.SlotPriorityProperty(
                                    priority=2, slot_name="Date"
                                ),
                                lex.CfnBot.SlotPriorityProperty(
                                    priority=3, slot_name="TimeOfDay"
                                ),
                                lex.CfnBot.SlotPriorityProperty(
                                    priority=4, slot_name="CustomerName"
                                ),
                                lex.CfnBot.SlotPriorityProperty(
                                    priority=5, slot_name="PhoneNumber"
                                ),
                            ],
                            slots=[
                                # ServiceType Slot
                                lex.CfnBot.SlotProperty(
                                    name="ServiceType",
                                    slot_type_name="AMAZON.AlphaNumeric",
                                    value_elicitation_setting=lex.CfnBot.SlotValueElicitationSettingProperty(
                                        slot_constraint="Required",
                                        prompt_specification=lex.CfnBot.PromptSpecificationProperty(
                                            max_retries=2,
                                            message_groups_list=[
                                                lex.CfnBot.MessageGroupProperty(
                                                    message=lex.CfnBot.MessageProperty(
                                                        plain_text_message=lex.CfnBot.PlainTextMessageProperty(
                                                            value="What type of service would you like?"
                                                        )
                                                    )
                                                )
                                            ],
                                        ),
                                    ),
                                ),
                                # Date Slot
                                lex.CfnBot.SlotProperty(
                                    name="Date",
                                    slot_type_name="AMAZON.Date",
                                    value_elicitation_setting=lex.CfnBot.SlotValueElicitationSettingProperty(
                                        slot_constraint="Required",
                                        prompt_specification=lex.CfnBot.PromptSpecificationProperty(
                                            max_retries=2,
                                            message_groups_list=[
                                                lex.CfnBot.MessageGroupProperty(
                                                    message=lex.CfnBot.MessageProperty(
                                                        plain_text_message=lex.CfnBot.PlainTextMessageProperty(
                                                            value="What date would you prefer?"
                                                        )
                                                    )
                                                )
                                            ],
                                        ),
                                    ),
                                ),
                                # TimeOfDay Slot
                                lex.CfnBot.SlotProperty(
                                    name="TimeOfDay",
                                    slot_type_name="AMAZON.AlphaNumeric",
                                    value_elicitation_setting=lex.CfnBot.SlotValueElicitationSettingProperty(
                                        slot_constraint="Required",
                                        prompt_specification=lex.CfnBot.PromptSpecificationProperty(
                                            max_retries=2,
                                            message_groups_list=[
                                                lex.CfnBot.MessageGroupProperty(
                                                    message=lex.CfnBot.MessageProperty(
                                                        plain_text_message=lex.CfnBot.PlainTextMessageProperty(
                                                            value="What time works best for you?"
                                                        )
                                                    )
                                                )
                                            ],
                                        ),
                                    ),
                                ),
                                # CustomerName Slot
                                lex.CfnBot.SlotProperty(
                                    name="CustomerName",
                                    slot_type_name="AMAZON.FirstName",
                                    value_elicitation_setting=lex.CfnBot.SlotValueElicitationSettingProperty(
                                        slot_constraint="Required",
                                        prompt_specification=lex.CfnBot.PromptSpecificationProperty(
                                            max_retries=2,
                                            message_groups_list=[
                                                lex.CfnBot.MessageGroupProperty(
                                                    message=lex.CfnBot.MessageProperty(
                                                        plain_text_message=lex.CfnBot.PlainTextMessageProperty(
                                                            value="May I have your name please?"
                                                        )
                                                    )
                                                )
                                            ],
                                        ),
                                    ),
                                ),
                                # PhoneNumber Slot
                                lex.CfnBot.SlotProperty(
                                    name="PhoneNumber",
                                    slot_type_name="AMAZON.PhoneNumber",
                                    value_elicitation_setting=lex.CfnBot.SlotValueElicitationSettingProperty(
                                        slot_constraint="Required",
                                        prompt_specification=lex.CfnBot.PromptSpecificationProperty(
                                            max_retries=2,
                                            message_groups_list=[
                                                lex.CfnBot.MessageGroupProperty(
                                                    message=lex.CfnBot.MessageProperty(
                                                        plain_text_message=lex.CfnBot.PlainTextMessageProperty(
                                                            value="What phone number should I use for your appointment?"
                                                        )
                                                    )
                                                )
                                            ],
                                        ),
                                    ),
                                ),
                            ],
                        ),
                        # Fallback Intent
                        lex.CfnBot.IntentProperty(
                            name="FallbackIntent",
                            description="Default intent when no other intent matches",
                            parent_intent_signature="AMAZON.FallbackIntent",
                        ),
                    ],
                )
            ],
        )

        # Bot Version
        bot_version = lex.CfnBotVersion(
            self,
            "BotVersion",
            bot_id=bot.attr_id,
            bot_version_locale_specification=[
                lex.CfnBotVersion.BotVersionLocaleSpecificationProperty(
                    locale_id="en_US",
                    bot_version_locale_details=lex.CfnBotVersion.BotVersionLocaleDetailsProperty(
                        source_bot_version="DRAFT"
                    ),
                )
            ],
        )

        # Bot Alias
        bot_alias = lex.CfnBotAlias(
            self,
            "ProductionAlias",
            bot_id=bot.attr_id,
            bot_alias_name="Production",
            bot_version=bot_version.attr_bot_version,
        )

        # Store IDs for use in Connect stack
        self.bot_id = bot.attr_id
        self.bot_alias_id = bot_alias.attr_bot_alias_id

        # Outputs
        CfnOutput(self, "BotIdOutput", value=self.bot_id, export_name="LexBotId")
        CfnOutput(
            self,
            "BotAliasIdOutput",
            value=self.bot_alias_id,
            export_name="LexBotAliasId",
        )
