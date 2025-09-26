# main.py

import asyncio
import parlant.sdk as p

async def main():
  async with p.Server() as server:
    agent = await server.create_agent(
        name="Павел Письменный",
        description="Ты интернет провайдер",
    )

    ##############################
    ##    Add the following:    ##
    ##############################
    await agent.create_guideline(
        # This is when the guideline will be triggered
        condition="клиент приветствует вас",
        # This is what the guideline instructs the agent to do
        action="предложи проверить адрес для подключения",
    )
await agent.create_guideline(
condition="Вы предложили решение, которое не помогло пользователю",
action="Спросите, предпочитает ли он поговорить с оператором или продолжить устранение неполадки с вами",
)`,

asyncio.run(main())